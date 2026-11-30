"""
RAG Knowledge Base Router
- /api/rag/status: Embeddings & Docling sidecar status
- /api/rag/documents: List & upload per-user knowledge documents
- /api/rag/documents/{doc_id}: Delete user-owned knowledge document (403 on cross-user)
- /api/rag/query: Semantic retrieval over user's knowledge base
"""

from typing import Optional
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import UserModel
from services.auth import get_current_user
from services.rag_service import rag_service

router = APIRouter(prefix="/api/rag", tags=["rag"])


class RagQueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    top_k: int = Field(4, ge=1, le=20)
    document_id: Optional[str] = None


@router.get("/status")
async def get_rag_status(current_user: UserModel = Depends(get_current_user)):
    """Return availability of TEI Embeddings & Docling parser sidecars."""
    return await rag_service.get_status()


@router.get("/documents")
async def list_rag_documents(
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all knowledge documents owned by the authenticated user."""
    docs = await rag_service.list_documents(db, current_user.id)
    return {
        "documents": [
            {
                "id": d.id,
                "filename": d.filename,
                "content_type": d.content_type,
                "char_count": d.char_count,
                "chunk_count": d.chunk_count,
                "parser_used": d.parser_used,
                "created_at": d.created_at.isoformat() if d.created_at else None,
            }
            for d in docs
        ]
    }


@router.post("/documents")
async def upload_rag_document(
    file: UploadFile = File(...),
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Parse, chunk, embed, and store a document in the user's private RAG knowledge base."""
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Uploaded document is empty.")
    if len(raw) > 25 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Document exceeds 25 MB limit.")

    try:
        doc = await rag_service.ingest_document(
            db=db,
            user_id=current_user.id,
            filename=file.filename or "document.txt",
            content_type=file.content_type or "text/plain",
            file_bytes=raw,
        )
        return {
            "id": doc.id,
            "filename": doc.filename,
            "char_count": doc.char_count,
            "chunk_count": doc.chunk_count,
            "parser_used": doc.parser_used,
            "created_at": doc.created_at.isoformat() if doc.created_at else None,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=415, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Document ingestion failed: {e}")


@router.delete("/documents/{doc_id}")
async def delete_rag_document(
    doc_id: str,
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a user-owned knowledge document. Blocks cross-user deletion with 403."""
    try:
        deleted = await rag_service.delete_document(db, doc_id, current_user.id)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"status": "deleted", "id": doc_id}


@router.post("/query")
async def query_rag_knowledge_base(
    req: RagQueryRequest,
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve top-k semantically relevant chunks from the user's knowledge base."""
    results = await rag_service.query_documents(
        db=db,
        user_id=current_user.id,
        query=req.query,
        top_k=req.top_k,
        document_id=req.document_id,
    )
    return {"query": req.query, "matches": results}
