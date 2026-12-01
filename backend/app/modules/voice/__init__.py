"""Voice (optional): speech to text with a whisper.cpp server, text to speech with a Piper HTTP server.

config.yaml:
  voice:
    stt_url: http://whisper:8080/inference    # whisper.cpp "server" example, POST multipart "file"
    tts_url: http://piper:5000/               # Piper HTTP server (python -m piper.http_server), optional
Both run locally, audio never leaves your server. Voice models are downloaded when you set them up
(they are NOT part of this repository, check the license of the voice you pick, see docs).
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.core.auth import require_module
from app.core.config import Person
from app.core.module import AppContext, Module

MAX_AUDIO = 15 * 1024 * 1024


class SpeakIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


def setup(ctx: AppContext, settings: dict) -> Module:
    stt = settings.get("stt_url")
    tts = settings.get("tts_url")
    router = APIRouter(prefix="/api/voice", tags=["voice"])
    allowed = require_module("voice")

    @router.get("")
    def info(_: Person = Depends(allowed)):
        return {"stt": bool(stt), "tts": bool(tts)}

    @router.post("/transcribe")
    async def transcribe(file: UploadFile = File(...), person: Person = Depends(allowed)):
        if not stt:
            raise HTTPException(404, "stt_not_configured")
        if (file.size or 0) > MAX_AUDIO:
            raise HTTPException(413, "audio_too_large")
        audio = await file.read(MAX_AUDIO + 1)
        if len(audio) > MAX_AUDIO:
            raise HTTPException(413, "audio_too_large")
        lang = person.language or ctx.config.household.language
        r = await ctx.http.post(stt, files={"file": (file.filename or "audio.webm", audio, file.content_type)},
                                data={"response_format": "json", "language": lang}, timeout=120)
        if r.status_code >= 400:
            raise HTTPException(502, "stt_failed")
        return {"text": (r.json().get("text") or "").strip()}

    @router.post("/speak")
    async def speak(body: SpeakIn, _: Person = Depends(allowed)):
        if not tts:
            raise HTTPException(404, "tts_not_configured")
        r = await ctx.http.post(tts, json={"text": body.text}, timeout=60)
        if r.status_code >= 400:  # older Piper servers take the text as query parameter
            r = await ctx.http.get(tts, params={"text": body.text}, timeout=60)
        if r.status_code >= 400:
            raise HTTPException(502, "tts_failed")
        return Response(r.content, media_type="audio/wav")

    return Module(id="voice", router=router)
