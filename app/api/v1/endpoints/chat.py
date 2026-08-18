from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.agents.master_agent import handle_chat
from app.db.session import get_db
from app.schemas.chat import ChatRequest, ChatResponse

router = APIRouter()


@router.post("/chat", response_model=ChatResponse, summary="Main FE -> Backend chat entrypoint (Dia.3)")
async def chat(payload: ChatRequest, db: Session = Depends(get_db)) -> ChatResponse:
    """
    Receives the Front-End payload exactly as specified on the Functional
    Flow board, runs it through the Master/Processing Agent, and returns
    the generated answer plus routing metadata.
    """
    return await handle_chat(db, payload)
