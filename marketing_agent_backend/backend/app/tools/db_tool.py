"""
"DB TOOL: form the SQL query to extract info, generate response based on
info" from Dia.1 (the "DB - Tables" loop). Handles structured questions
like "How many orders did I close this month for Product X?".

Safety: the LLM only ever produces a *plan* (table + filters), never raw
SQL text. We build the parameterised query ourselves from that plan, so
there is no risk of SQL injection via the model.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.services.llm_service import llm_complete, llm_complete_json
from app.services.product_name_service import resolve_product_name

PLAN_PROMPT = """You translate a sales employee's question about their own
orders/products into a query plan. Return JSON:
{"metric": "count"|"sum_amount"|"list", "entity": "orders",
 "filters": {"prod_id": "<id or null>", "year": <int or null>, "month": <int or null>}}
Only ever target the employee's own emp_id (already applied server-side)."""

RESPONSE_PROMPT = """You are a sales-ops assistant. Given a question and a
computed numeric/tabular result, answer in one or two natural sentences."""


def run(db: Session, *, emp_id: str, question: str) -> dict:
    product = resolve_product_name(db, question)
    plan = llm_complete_json(PLAN_PROMPT, question)

    filters = plan.get("filters", {}) or {}
    prod_id = product.prod_id if product.resolved else filters.get("prod_id")
    year = filters.get("year") or datetime.utcnow().year
    month = filters.get("month") or datetime.utcnow().month
    metric = plan.get("metric", "count")

    base_sql = "SELECT COUNT(*) AS cnt, COALESCE(SUM(amount), 0) AS total FROM ORDERS WHERE emp_id = :emp_id"
    params: dict = {"emp_id": emp_id}

    if prod_id:
        base_sql += " AND prod_id = :prod_id"
        params["prod_id"] = prod_id
    if year:
        base_sql += " AND YEAR(date) = :year"
        params["year"] = year
    if month:
        base_sql += " AND MONTH(date) = :month"
        params["month"] = month

    row = db.execute(text(base_sql), params).one()
    result_text = f"count={row.cnt}, total_amount={row.total}"

    answer = llm_complete(RESPONSE_PROMPT, f"Question: {question}\nMetric requested: {metric}\nResult: {result_text}")
    return {"answer": answer, "raw_result": {"count": row.cnt, "total_amount": float(row.total)}}
