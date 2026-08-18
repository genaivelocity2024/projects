"""
"Doc reader tool: Access employee level docs and policy docs to ans queries
of the sales person" (1b). Backs the "RAG BASED TOOL" <-> "Policy, Product
Details, PDF" loop in Dia.1.

Access-controlled per the "Access notes" board: an employee-tier user's
retrieval is scoped to their own prod_id; a manager-tier user searches
unscoped.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.config import resolve_access
from app.db import crud
from app.services.llm_service import llm_complete
from app.services.vector_db_service import retrieve

SYSTEM_PROMPT = """You are the Doc Reader agent. Answer the sales employee's
question using ONLY the provided policy/product excerpts. If the excerpts
don't contain the answer, say so plainly instead of guessing."""


def run(db: Session, *, emp_id: str, employee_tier: str, question: str) -> dict:
    access = resolve_access(employee_tier)
    prod_scope = None
    if access["scope"] == "product":
        employee = crud.get_employee(db, emp_id)
        prod_scope = employee.prod_id if employee else None

    hits = retrieve(question, top_k=4, prod_id=prod_scope)

    if not hits:
        return {"answer": "I couldn't find that in the policy or product documentation available to you."}

    context = "\n---\n".join(h["text"] for h in hits)
    answer = llm_complete(SYSTEM_PROMPT, f"Question: {question}\n\nExcerpts:\n{context}")
    return {"answer": answer, "sources": [h["metadata"] for h in hits]}
