from fastapi import APIRouter

from app.api.v1.endpoints import chat, image, speech

api_router = APIRouter()
api_router.include_router(chat.router, tags=["chat"])
api_router.include_router(image.router, tags=["image"])
api_router.include_router(speech.router, tags=["speech"])
