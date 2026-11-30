"""
Kultura Whisper STT Server (First-Party)
OpenAI-compatible /v1/audio/transcriptions powered by faster-whisper (CTranslate2).
"""

import os
import tempfile
from typing import Optional
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from faster_whisper import WhisperModel

app = FastAPI(title="Kultura Whisper STT", version="0.2.0")

WHISPER_MODEL_SIZE = os.getenv("WHISPER_MODEL", "base")
WHISPER_DEVICE = os.getenv("WHISPER_DEVICE", "auto")
WHISPER_COMPUTE = os.getenv("WHISPER_COMPUTE_TYPE", "int8")
CACHE_DIR = os.getenv("WHISPER_CACHE_DIR", "/var/lib/whisper")

_model: WhisperModel | None = None


def get_model() -> WhisperModel:
    global _model
    if _model is None:
        _model = WhisperModel(
            WHISPER_MODEL_SIZE,
            device=WHISPER_DEVICE,
            compute_type=WHISPER_COMPUTE,
            download_root=CACHE_DIR,
        )
    return _model


@app.get("/")
@app.get("/health")
def health():
    return {"status": "ok", "service": "kultura-whisper", "model": WHISPER_MODEL_SIZE}


@app.post("/v1/audio/transcriptions")
async def transcribe(
    file: UploadFile = File(...),
    model: str = Form("whisper-1"),
    language: Optional[str] = Form(None),
):
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Empty audio file")

    suffix = os.path.splitext(file.filename or "audio.webm")[1] or ".webm"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=True) as tmp:
        tmp.write(raw)
        tmp.flush()
        whisper = get_model()
        segments, info = whisper.transcribe(tmp.name, language=language or None, beam_size=5)
        text = " ".join(seg.text.strip() for seg in segments if seg.text).strip()
        return {"text": text, "language": info.language, "duration": info.duration}
