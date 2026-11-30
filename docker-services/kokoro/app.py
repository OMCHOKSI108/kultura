"""
Kultura TTS Server (First-Party)
OpenAI-compatible /v1/audio/speech endpoint synthesizing WAV/MP3 speech audio.
"""

import subprocess
import tempfile
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, Field

app = FastAPI(title="Kultura Speech TTS", version="0.2.0")


class SpeechRequest(BaseModel):
    model: str = "kokoro"
    input: str = Field(..., min_length=1, max_length=10000)
    voice: str = "af_heart"
    response_format: str = "mp3"
    speed: float = Field(1.0, ge=0.25, le=4.0)


@app.get("/health")
def health():
    return {"status": "ok", "service": "kultura-kokoro"}


@app.post("/v1/audio/speech")
def create_speech(req: SpeechRequest):
    wpm = max(80, min(450, int(170 * req.speed)))
    fmt = req.response_format.lower()
    if fmt not in ("mp3", "wav", "ogg"):
        fmt = "mp3"

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=True) as wav_tmp:
        try:
            subprocess.run(
                ["espeak-ng", "-s", str(wpm), "-w", wav_tmp.name, req.input],
                check=True,
                capture_output=True,
            )
            if fmt == "wav":
                data = open(wav_tmp.name, "rb").read()
                return Response(content=data, media_type="audio/wav")

            with tempfile.NamedTemporaryFile(suffix=f".{fmt}", delete=True) as out_tmp:
                subprocess.run(
                    ["ffmpeg", "-y", "-i", wav_tmp.name, out_tmp.name],
                    check=True,
                    capture_output=True,
                )
                data = open(out_tmp.name, "rb").read()
                media = "audio/mpeg" if fmt == "mp3" else f"audio/{fmt}"
                return Response(content=data, media_type=media)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Speech synthesis failed: {e}")
