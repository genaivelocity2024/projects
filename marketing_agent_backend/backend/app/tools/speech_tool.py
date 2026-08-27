"""
"Text to speech and speech to text: for conversation through voice commands"
(Stage 2b). Thin adapters over configurable provider endpoints (Azure
Speech / Google STT-TTS / etc.) — swap the provider URL in .env without
touching call sites.
"""
from __future__ import annotations

import httpx

from app.core.config import get_settings

settings = get_settings()


async def speech_to_text(audio_bytes: bytes, content_type: str = "audio/wav") -> str:
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.post(
            settings.stt_provider_url,
            content=audio_bytes,
            headers={"Content-Type": content_type},
        )
        resp.raise_for_status()
        return resp.json().get("transcript", "")


async def text_to_speech(text: str, voice: str = "default") -> bytes:
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.post(
            settings.tts_provider_url,
            json={"text": text, "voice": voice},
        )
        resp.raise_for_status()
        return resp.content
