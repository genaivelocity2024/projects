"""
"Follow up tool: To decide whether que is standalone or follow up" (1d).

Reads recent LOGS rows for the same session_id and asks the LLM whether the
new question depends on that context. Returns the resolved/expanded question
plus the query mode, so downstream tools always work with a self-contained
question.
"""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.db import crud
from app.schemas.common import QueryMode
from app.services.llm_service import llm_complete_json

SYSTEM_PROMPT = """You are the Follow-up Tool inside a sales-enablement chatbot's Master Agent.
Given the last few turns of a session and a new question, decide:
1. Whether the new question is STANDALONE (fully understandable on its own) or a
   FOLLOW_UP (depends on prior context, e.g. uses "he", "that", "again", "also").
2. If FOLLOW_UP, rewrite the question so it is self-contained, using the prior
   context to fill in what is missing.

Return JSON: {"mode": "standalone"|"follow_up", "resolved_question": "<string>"}"""


@dataclass
class FollowUpResult:
    mode: QueryMode
    resolved_question: str


def classify_and_resolve(db: Session, session_id: str, question: str) -> FollowUpResult:
    history = crud.get_recent_session_logs(db, session_id, limit=5)

    if not history:
        return FollowUpResult(mode=QueryMode.STANDALONE, resolved_question=question)

    transcript = "\n".join(
        f"Q: {row.question}\nA: {row.response or '(pending)'}" for row in reversed(history)
    )
    user_prompt = f"Session history:\n{transcript}\n\nNew question: {question}"

    result = llm_complete_json(SYSTEM_PROMPT, user_prompt)
    mode_str = result.get("mode", "standalone")
    resolved = result.get("resolved_question") or question

    mode = QueryMode.FOLLOW_UP if mode_str == "follow_up" else QueryMode.STANDALONE
    return FollowUpResult(mode=mode, resolved_question=resolved)
