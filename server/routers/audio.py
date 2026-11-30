"""
Audio Router (Voice STT & TTS)
- /api/audio/status: Availability of Whisper STT & Kokoro TTS sidecars
- /api/audio/transcribe & /v1/audio/transcriptions: OpenAI-compatible STT
- /api/audio/speech & /v1/audio/speech: OpenAI-compatible TTS
"""

from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from pydantic import BaseModel, Field

from models import UserModel
from services.auth import get_current_user
from services.audio_service import audio_service

router = APIRouter(tags=["audio"])


class SpeechRequest(BaseModel):
    input: str = Field(..., min_length=1, max_length=10000)
    voice: str = "af_heart"
    model: str = "kokoro"
    response_format: str = "mp3"
    speed: float = Field(1.0, ge=0.25, le=4.0)


@router.get("/api/audio/status")
async def get_audio_status(current_user: UserModel = Depends(get_current_user)):
    """Check availability of Whisper STT and Kokoro TTS sidecars."""
    return await audio_service.get_status()


@router.post("/api/audio/transcribe")
@router.post("/v1/audio/transcriptions")
async def transcribe_audio(
    file: UploadFile = File(...),
    model: str = Form("whisper-1"),
    language: Optional[str] = Form(None),
    current_user: UserModel = Depends(get_current_user),
):
    """Transcribe audio into text via Whisper STT."""
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Empty audio file uploaded.")
    try:
        return await audio_service.transcribe_audio(
            file_bytes=raw,
            filename=file.filename or "audio.webm",
            model=model,
            language=language,
        )
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Whisper STT error: {e}")


@router.post("/api/audio/speech")
@router.post("/v1/audio/speech")
async def synthesize_speech(
    req: SpeechRequest,
    current_user: UserModel = Depends(get_current_user),
):
    """Synthesize speech audio from text via Kokoro TTS."""
    try:
        audio_bytes, content_type = await audio_service.synthesize_speech(
            text=req.input,
            voice=req.voice,
            model=req.model,
            response_format=req.response_format,
            speed=req.speed,
        )
        return Response(content=audio_bytes, media_type=content_type)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Kokoro TTS error: {e}")
