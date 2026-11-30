"""
RAG Knowledge Base Service
Integrates ParseCrate (Docling) + EmbedCrate (HF TEI) + PostgreSQL chunk storage
with strict per-user RBAC isolation and deterministic local fallbacks.
"""

import hashlib
import logging
import math
import uuid
from typing import Optional
import httpx
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from models import KnowledgeDocumentModel, KnowledgeChunkModel

logger = logging.getLogger("kultura.rag")

PLAIN_TEXT_EXTENSIONS = {
    ".txt", ".md", ".markdown", ".csv", ".json", ".yaml", ".yml",
    ".py", ".ts", ".tsx", ".js", ".jsx", ".html", ".css", ".sql", ".sh", ".log"
}


async def _resolve_endpoint(primary: str, fallback: str, health_path: str = "/health") -> Optional[str]:
    async with httpx.AsyncClient(timeout=2.0) as client:
        for base in (primary, fallback):
            try:
                res = await client.get(f"{base.rstrip('/')}{health_path}")
                if res.status_code < 500:
                    return base.rstrip("/")
            except Exception:
                continue
    return None


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 120) -> list[str]:
    """Split text into overlapping character chunks preserving word boundaries where possible."""
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks: list[str] = []
    start = 0
    step = max(1, chunk_size - overlap)
    while start < len(cleaned):
        end = min(len(cleaned), start + chunk_size)
        chunks.append(cleaned[start:end].strip())
        if end >= len(cleaned):
            break
        start += step
    return chunks


def _local_fallback_embedding(text: str, dim: int = 128) -> list[float]:
    """Deterministic L2-normalized feature-hash vector when EmbedCrate sidecar is offline."""
    vec = [0.0] * dim
    tokens = text.lower().split()
    if not tokens:
        return vec
    for tok in tokens:
        digest = hashlib.blake2b(tok.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(digest[:4], "big") % dim
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[idx] += sign
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


class RagService:
    """Handles document parsing, embedding, storage, and semantic retrieval."""

    async def get_status(self) -> dict:
        emb_url = await _resolve_endpoint(settings.EMBEDDINGS_BASE_URL, settings.LOCAL_EMBEDDINGS_URL, "/health")
        doc_url = await _resolve_endpoint(settings.DOCLING_BASE_URL, settings.LOCAL_DOCLING_URL, "/health")
        return {
            "embeddings": {
                "provider": "tei-embeddings",
                "available": emb_url is not None,
                "endpoint": emb_url,
                "fallback_active": emb_url is None,
            },
            "parser": {
                "provider": "docling",
                "available": doc_url is not None,
                "endpoint": doc_url,
                "native_text_supported": True,
            },
        }

    async def parse_document(self, file_bytes: bytes, filename: str) -> tuple[str, str]:
        """Parse document bytes to text. Uses Docling when available, or native UTF-8 for plain text."""
        lower = filename.lower()
        docling_url = await _resolve_endpoint(settings.DOCLING_BASE_URL, settings.LOCAL_DOCLING_URL, "/health")
        if docling_url:
            try:
                async with httpx.AsyncClient(timeout=120.0) as client:
                    files = {"files": (filename, file_bytes, "application/octet-stream")}
                    res = await client.post(f"{docling_url}/v1alpha/convert/file", files=files)
                    if res.status_code == 200:
                        data = res.json()
                        md = data.get("document", {}).get("md_content") or data.get("text") or ""
                        if md.strip():
                            return md, "docling"
            except Exception as e:
                logger.warning(f"Docling parse fallback for {filename}: {e}")

        if any(lower.endswith(ext) for ext in PLAIN_TEXT_EXTENSIONS):
            return file_bytes.decode("utf-8", errors="replace"), "native"

        raise RuntimeError(
            f"Unsupported binary document '{filename}' without Docling running. "
            "Start Docling with: docker compose --profile rag up -d"
        )

    async def embed_texts(self, texts: list[str]) -> tuple[list[list[float]], str]:
        """Generate embeddings via EmbedCrate (TEI), falling back to local feature hashing."""
        emb_url = await _resolve_endpoint(settings.EMBEDDINGS_BASE_URL, settings.LOCAL_EMBEDDINGS_URL, "/health")
        if emb_url:
            try:
                async with httpx.AsyncClient(timeout=60.0) as client:
                    res = await client.post(
                        f"{emb_url}/v1/embeddings",
                        json={"input": texts, "model": "BAAI/bge-small-en-v1.5"},
                    )
                    if res.status_code == 200:
                        items = res.json().get("data", [])
                        if len(items) == len(texts):
                            vectors = [item["embedding"] for item in sorted(items, key=lambda x: x.get("index", 0))]
                            return vectors, "BAAI/bge-small-en-v1.5"
            except Exception as e:
                logger.warning(f"Embeddings sidecar fallback: {e}")

        return [_local_fallback_embedding(t) for t in texts], "kultura-local-bow-128"

    async def ingest_document(
        self,
        db: AsyncSession,
        user_id: str,
        filename: str,
        content_type: str,
        file_bytes: bytes,
    ) -> KnowledgeDocumentModel:
        text, parser_used = await self.parse_document(file_bytes, filename)
        chunks = chunk_text(text)
        if not chunks:
            raise ValueError("Document contained no extractable text.")

        vectors, emb_model = await self.embed_texts(chunks)

        doc_id = f"doc_{uuid.uuid4().hex[:12]}"
        doc = KnowledgeDocumentModel(
            id=doc_id,
            user_id=user_id,
            filename=filename,
            content_type=content_type or "text/plain",
            char_count=len(text),
            chunk_count=len(chunks),
            parser_used=parser_used,
        )
        db.add(doc)

        for idx, (chunk_str, vec) in enumerate(zip(chunks, vectors)):
            db.add(
                KnowledgeChunkModel(
                    id=f"chk_{uuid.uuid4().hex[:12]}",
                    document_id=doc_id,
                    user_id=user_id,
                    chunk_index=idx,
                    content=chunk_str,
                    embedding=vec,
                    embedding_model=emb_model,
                )
            )

        await db.commit()
        await db.refresh(doc)
        return doc

    async def list_documents(self, db: AsyncSession, user_id: str) -> list[KnowledgeDocumentModel]:
        stmt = (
            select(KnowledgeDocumentModel)
            .where(KnowledgeDocumentModel.user_id == user_id)
            .order_by(KnowledgeDocumentModel.created_at.desc())
        )
        res = await db.execute(stmt)
        return list(res.scalars().all())

    async def delete_document(self, db: AsyncSession, doc_id: str, user_id: str) -> bool:
        stmt = select(KnowledgeDocumentModel).where(KnowledgeDocumentModel.id == doc_id)
        res = await db.execute(stmt)
        doc = res.scalar_one_or_none()
        if not doc:
            return False
        if doc.user_id != user_id:
            raise PermissionError("Cannot delete another user's knowledge document.")
        await db.execute(delete(KnowledgeDocumentModel).where(KnowledgeDocumentModel.id == doc_id))
        await db.commit()
        return True

    async def query_documents(
        self,
        db: AsyncSession,
        user_id: str,
        query: str,
        top_k: int = 4,
        document_id: Optional[str] = None,
    ) -> list[dict]:
        query_vecs, query_model = await self.embed_texts([query])
        query_vec = query_vecs[0]

        stmt = (
            select(KnowledgeChunkModel, KnowledgeDocumentModel.filename)
            .join(KnowledgeDocumentModel, KnowledgeChunkModel.document_id == KnowledgeDocumentModel.id)
            .where(KnowledgeChunkModel.user_id == user_id)
        )
        if document_id:
            stmt = stmt.where(KnowledgeChunkModel.document_id == document_id)

        res = await db.execute(stmt)
        rows = res.all()

        scored: list[dict] = []
        for chunk, filename in rows:
            # If chunk was embedded with a different dimension, compute compatible local score
            if len(chunk.embedding) != len(query_vec):
                q_vec_compat = _local_fallback_embedding(query)
                c_vec_compat = _local_fallback_embedding(chunk.content)
                score = cosine_similarity(q_vec_compat, c_vec_compat)
            else:
                score = cosine_similarity(query_vec, chunk.embedding)

            scored.append({
                "chunk_id": chunk.id,
                "document_id": chunk.document_id,
                "filename": filename,
                "chunk_index": chunk.chunk_index,
                "content": chunk.content,
                "score": round(float(score), 4),
                "embedding_model": chunk.embedding_model,
            })

        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:top_k]


rag_service = RagService()
