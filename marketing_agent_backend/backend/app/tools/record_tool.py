"""
"RECORD TOOL (Asking MAB to record data into the DB e.g. new event, email)"
from Dia.1. This is the write-path counterpart to db_tool.py's read-path.

MAB = Master Agent Bot (the orchestrator) — this tool is invoked when the
Master Agent decides the user is reporting something to be logged, e.g.
"Log a call with Priya about the new pricing" rather than asking a question.
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.db import crud
from app.services.llm_service import llm_complete_json

EXTRACTION_PROMPT = """You extract structured interaction data from a sales
employee's free-text statement so it can be written to a CRM.

Return JSON with keys: int_name (contact/customer name), int_type
(call|email|visit|meeting|other), product (product name mentioned, or ""),
details (a clean one-line summary), status (open|closed|follow_up_needed)."""


def run(db: Session, *, emp_id: str, question: str) -> dict:
    extracted = llm_complete_json(EXTRACTION_PROMPT, question)

    if not extracted.get("int_name"):
        return {"answer": "I couldn't tell who this interaction was with — could you name the contact?",
                "needs_clarification": True}

    row = crud.record_interaction(
        db,
        int_id=str(uuid.uuid4()),
        emp_id=emp_id,
        int_name=extracted.get("int_name", ""),
        int_type=extracted.get("int_type", "other"),
        product=extracted.get("product", ""),
        details=extracted.get("details", question),
        status=extracted.get("status", "open"),
    )
    return {
        "answer": f"Logged {row.int_type} with {row.int_name} ({row.status}).",
        "int_id": row.int_id,
    }
