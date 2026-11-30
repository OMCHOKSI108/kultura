"""
Audio Service (Voice STT & TTS)
Integrates ScribeCrate (Whisper STT) and SpeakCrate (Kokoro TTS) with automatic
Docker/localhost endpoint resolution and health probing.
"""

import logging
from typing import Optional
import httpx

from config import settings

logger = logging.getLogger("kultura.audio")


async def _resolve_endpoint(primary: str, fallback: str, health_path: str = "/health") -> Optional[str]:
    """Return the first reachable endpoint URL, or None if unavailable."""
    async with httpx.AsyncClient(timeout=2.5) as client:
        for base in (primary, fallback):
            try:
                res = await client.get(f"{base.rstrip('/')}{health_path}")
                if res.status_code < 500:
                    return base.rstrip("/")
            except Exception:
                continue
    return None


class AudioService:
    """Orchestrates Whisper Speech-to-Text and Kokoro Text-to-Speech sidecars."""

    async def get_status(self) -> dict:
        whisper_url = await _resolve_endpoint(settings.WHISPER_BASE_URL, settings.LOCAL_WHISPER_URL, "/")
        kokoro_url = await _resolve_endpoint(settings.KOKORO_BASE_URL, settings.LOCAL_KOKORO_URL, "/health")
        return {
            "stt": {
                "provider": "whisper",
                "available": whisper_url is not None,
                "endpoint": whisper_url,
            },
            "tts": {
                "provider": "kokoro",
                "available": kokoro_url is not None,
                "endpoint": kokoro_url,
                "default_voice": "af_heart",
            },
        }

    async def transcribe_audio(
        self,
        file_bytes: bytes,
        filename: str = "audio.webm",
        model: str = "whisper-1",
        language: Optional[str] = None,
    ) -> dict:
        base_url = await _resolve_endpoint(settings.WHISPER_BASE_URL, settings.LOCAL_WHISPER_URL, "/")
        if not base_url:
            raise RuntimeError(
                "Whisper STT service is not running. Start it with: docker compose --profile voice up -d"
            )

        files = {"file": (filename, file_bytes, "application/octet-stream")}
        data = {"model": model}
        if language:
            data["language"] = language

        async with httpx.AsyncClient(timeout=120.0) as client:
            res = await client.post(f"{base_url}/v1/audio/transcriptions", files=files, data=data)
            res.raise_for_status()
            return res.json()

    async def synthesize_speech(
        self,
        text: str,
        voice: str = "af_heart",
        model: str = "kokoro",
        response_format: str = "mp3",
        speed: float = 1.0,
    ) -> tuple[bytes, str]:
        base_url = await _resolve_endpoint(settings.KOKORO_BASE_URL, settings.LOCAL_KOKORO_URL, "/health")
        if not base_url:
            raise RuntimeError(
                "Kokoro TTS service is not running. Start it with: docker compose --profile voice up -d"
            )

        payload = {
            "model": model,
            "input": text,
            "voice": voice,
            "response_format": response_format,
            "speed": speed,
        }
        async with httpx.AsyncClient(timeout=120.0) as client:
            res = await client.post(f"{base_url}/v1/audio/speech", json=payload)
            res.raise_for_status()
            content_type = res.headers.get("content-type", f"audio/{response_format}")
            return res.content, content_type


audio_service = AudioService()
