"""
"Daily activity: Helping agent to ans queries through RAG based agent - Daily
basis (ex. provide last interaction with customer)" (1a).

Matches the walked-through example on the Functional Flow board:
"What was my last call with Jhon?"
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.db import crud
from app.services.account_name_service import resolve_account_name
from app.services.llm_service import llm_complete

SYSTEM_PROMPT = """You are the Daily Activity agent for a field-sales chatbot.
Summarise the given interaction record for the sales employee in one or two
clear sentences. Be factual, no speculation."""


def run(db: Session, *, emp_id: str, area: str, question: str) -> dict:
    # naive first-name extraction; production would use an NER/LLM step
    words = [w.strip("?.,!") for w in question.split()]
    name_candidates = [w for w in words if w[:1].isupper() and w.lower() not in {"what", "jhon's"}]
    name_mention = name_candidates[-1] if name_candidates else None

    if name_mention:
        account = resolve_account_name(db, name_mention, area)
        if not account.resolved and account.clarification_prompt:
            return {
                "answer": account.clarification_prompt,
                "needs_clarification": True,
                "candidates": account.candidates,
            }
        contact_name = account.cust_name if account.resolved else name_mention
    else:
        contact_name = None

    interaction = crud.get_last_interaction(db, emp_id=emp_id, contact_name=contact_name)

    if not interaction:
        return {"answer": f"No recorded interactions found{f' with {contact_name}' if contact_name else ''}.",
                "needs_clarification": False}

    context = (
        f"Contact: {interaction.int_name}\n"
        f"Type: {interaction.int_type}\n"
        f"When: {interaction.int_date_time}\n"
        f"Product: {interaction.product}\n"
        f"Details: {interaction.details}\n"
        f"Status: {interaction.status}"
    )
    answer = llm_complete(SYSTEM_PROMPT, f"Question: {question}\n\nRecord:\n{context}")
    return {"answer": answer, "needs_clarification": False}
