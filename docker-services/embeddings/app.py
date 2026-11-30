"""
Kultura Embeddings Server (First-Party)
OpenAI-compatible /v1/embeddings powered by ONNX Runtime + FastEmbed (BAAI/bge-small-en-v1.5).
"""

import os
from typing import Union
from fastapi import FastAPI
from fastembed import TextEmbedding
from pydantic import BaseModel

app = FastAPI(title="Kultura Embeddings Server", version="0.2.0")

MODEL_NAME = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
CACHE_DIR = os.getenv("FASTEMBED_CACHE_PATH", "/var/lib/embeddings")

_model: TextEmbedding | None = None


def get_model() -> TextEmbedding:
    global _model
    if _model is None:
        _model = TextEmbedding(model_name=MODEL_NAME, cache_dir=CACHE_DIR)
    return _model


class EmbeddingsRequest(BaseModel):
    input: Union[str, list[str]]
    model: str = MODEL_NAME


@app.get("/health")
def health():
    return {"status": "ok", "service": "kultura-embeddings", "model": MODEL_NAME}


@app.post("/v1/embeddings")
def create_embeddings(req: EmbeddingsRequest):
    texts = [req.input] if isinstance(req.input, str) else req.input
    model = get_model()
    vectors = [vec.tolist() for vec in model.embed(texts)]
    return {
        "object": "list",
        "model": MODEL_NAME,
        "data": [
            {"object": "embedding", "index": idx, "embedding": vec}
            for idx, vec in enumerate(vectors)
        ],
    }
