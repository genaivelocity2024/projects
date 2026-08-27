"""
"Performance assesement: Asses employees performance base on monthly work
done" (1c). Manager-only per the "Access notes" board.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.config import resolve_access
from app.db import crud
from app.services.llm_service import llm_complete

SYSTEM_PROMPT = """You are the Performance Assessment agent. Given a month's
raw counts of interactions and orders for a sales employee, write a concise
(3-4 sentence) performance summary: volume of activity, order conversion,
and one suggestion for improvement. Be constructive, not judgmental."""


def run(db: Session, *, emp_id: str, employee_tier: str, year: int, month: int) -> dict:
    access = resolve_access(employee_tier)
    if access["role"] != "manager":
        return {"answer": "Performance assessment is only available to managers.", "authorized": False}

    interactions = crud.get_monthly_interactions(db, emp_id, year, month)
    orders = crud.get_monthly_orders(db, emp_id, year, month)

    stats = (
        f"Employee: {emp_id}\n"
        f"Month: {year}-{month:02d}\n"
        f"Total interactions: {len(interactions)}\n"
        f"Total orders: {len(orders)}\n"
        f"Total order value: {sum(o.amount or 0 for o in orders):.2f}"
    )
    answer = llm_complete(SYSTEM_PROMPT, stats)
    return {"answer": answer, "authorized": True, "stats": stats}
