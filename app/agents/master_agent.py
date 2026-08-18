"""
The "Processing Agent" diamond in Dia. 1 — the Master Agent that:
  1. Runs the Follow-up Tool to resolve standalone vs follow-up (1d).
  2. Classifies intent and dispatches to exactly one downstream tool.
  3. Wraps everything in timing + LOGS instrumentation.

This is intentionally the ONLY place that knows about every tool — each tool
module stays single-purpose and unaware of the others (Dia.1 fan-out).
"""
from __future__ import annotations

import time
import uuid

from sqlalchemy.orm import Session

from app.agents.follow_up_tool import classify_and_resolve
from app.db import crud
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.common import ToolType
from app.services.llm_service import llm_complete_json
from app.tools import (
    daily_activity_tool,
    doc_reader_tool,
    performance_assessment_tool,
    external_chatbot_tool,
    record_tool,
    db_tool,
)

INTENT_PROMPT = """You are the intent router for a field-sales Master Agent.
Classify the question into exactly one tool:

- daily_activity_tool: questions about past interactions/activity with a
  specific customer/contact (e.g. "what was my last call with X", "did I
  follow up with Y").
- doc_reader_tool: questions about company policy, product specs/docs.
- performance_assessment_tool: requests to assess/summarise an employee's
  own or a team's monthly performance.
- external_chatbot_tool: requests to raise a support ticket or anything
  needing an external system not covered above.
- record_tool: the user is REPORTING/LOGGING something that happened (a
  call, email, visit) rather than asking a question.
- db_tool: quantitative questions about orders/sales figures/products
  ("how many orders", "total sales of X this month").

Return JSON: {"tool": "<one of the above>"}"""


async def handle_chat(db: Session, req: ChatRequest) -> ChatResponse:
    req_id = str(uuid.uuid4())
    start = time.perf_counter()

    crud.create_log(db, req_id=req_id, session_id=req.session_id,
                     question=req.question, payload=req.model_dump_json())
    crud.update_log(db, req_id, status="PROCESSING")

    # Stage 1d: Follow-up Tool
    follow_up = classify_and_resolve(db, req.session_id, req.question)
    resolved_question = follow_up.resolved_question

    # Intent classification -> pick ONE tool (Dia.1 diamond fan-out)
    intent = llm_complete_json(INTENT_PROMPT, resolved_question)
    tool_name = intent.get("tool", "db_tool")

    tool_start = time.perf_counter()
    result, tool_used = await _dispatch(db, tool_name, req, resolved_question)
    time_execution = time.perf_counter() - tool_start

    response_time = time.perf_counter() - start

    crud.update_log(
        db, req_id,
        response=result.get("answer", ""),
        agents_scratchpad=str(result),
        tool_type=tool_used.value,
        memory=resolved_question,
        status="DONE",
        time_execution=time_execution,
        response_time=response_time,
    )

    return ChatResponse(
        req_id=req_id,
        session_id=req.session_id,
        answer=result.get("answer", ""),
        tool_used=tool_used,
        query_mode=follow_up.mode,
        time_execution=time_execution,
        response_time=response_time,
        status="DONE",
    )


async def _dispatch(db: Session, tool_name: str, req: ChatRequest, resolved_question: str):
    if tool_name == ToolType.DAILY_ACTIVITY.value:
        result = daily_activity_tool.run(db, emp_id=req.employee_id, area=req.area, question=resolved_question)
        return result, ToolType.DAILY_ACTIVITY

    if tool_name == ToolType.DOC_READER.value:
        result = doc_reader_tool.run(db, emp_id=req.employee_id, employee_tier=req.employee_tier,
                                      question=resolved_question)
        return result, ToolType.DOC_READER

    if tool_name == ToolType.PERFORMANCE_ASSESSMENT.value:
        result = performance_assessment_tool.run(
            db, emp_id=req.employee_id, employee_tier=req.employee_tier,
            year=req.datetime.year, month=req.datetime.month,
        )
        return result, ToolType.PERFORMANCE_ASSESSMENT

    if tool_name == ToolType.EXTERNAL_CHATBOT.value:
        result = await external_chatbot_tool.run(emp_id=req.employee_id, question=resolved_question, area=req.area)
        return result, ToolType.EXTERNAL_CHATBOT

    if tool_name == ToolType.RECORD_TOOL.value:
        result = record_tool.run(db, emp_id=req.employee_id, question=resolved_question)
        return result, ToolType.RECORD_TOOL

    # default / db_tool
    result = db_tool.run(db, emp_id=req.employee_id, question=resolved_question)
    return result, ToolType.DB_TOOL
