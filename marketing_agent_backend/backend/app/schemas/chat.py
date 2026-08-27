"""
Matches the payload shape captured on the "Functional Flow Diagram" board:

{
  "employee_id": "123",
  "employee_name": "abc",
  "employee_tier": "A2",
  "question": "What is what?",
  "area": "Pune",
  "country": "NZ",
  "datetime": "30 Feb 2079"
}
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.common import ToolType, QueryMode


class ChatRequest(BaseModel):
    employee_id: str
    employee_name: str
    employee_tier: str
    question: str
    area: str
    country: str
    datetime: datetime = Field(default_factory=datetime.utcnow)
    session_id: str = Field(..., description="Groups turns for follow-up detection")

    # Optional stage-2 payloads: if the FE already ran STT/image-OCR client side,
    # or wants the backend to do it, one of these may be attached.
    image_ref: Optional[str] = Field(
        default=None, description="Pointer/URL to an uploaded image awaiting processing"
    )
    audio_ref: Optional[str] = Field(
        default=None, description="Pointer/URL to an uploaded voice clip awaiting STT"
    )


class ToolTrace(BaseModel):
    tool: ToolType
    query_mode: QueryMode
    scratchpad: str


class ChatResponse(BaseModel):
    req_id: str
    session_id: str
    answer: str
    tool_used: ToolType
    query_mode: QueryMode
    time_execution: float
    response_time: float
    status: str
