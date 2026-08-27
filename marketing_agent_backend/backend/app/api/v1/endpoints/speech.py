from fastapi import APIRouter, UploadFile, File
from fastapi.responses import Response

from app.tools.speech_tool import speech_to_text, text_to_speech

router = APIRouter()


@router.post("/speech/stt", summary="Stage 2b: voice clip -> transcript")
async def stt(file: UploadFile = File(...)):
    audio_bytes = await file.read()
    transcript = await speech_to_text(audio_bytes, content_type=file.content_type or "audio/wav")
    return {
        "transcript": transcript,
        "note": "Send this transcript as `question` to /api/v1/chat.",
    }


@router.post("/speech/tts", summary="Stage 2b: text -> synthesised audio")
async def tts(text: str, voice: str = "default"):
    audio_bytes = await text_to_speech(text, voice=voice)
    return Response(content=audio_bytes, media_type="audio/mpeg")
