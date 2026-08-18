"""
"Account name service — Identify account id based on account name. If
multiple Jhon — Ask which Jhon (Kamble or Shinde) in the area. Based on SQL
query."

Any tool that needs to resolve a customer/account mentioned in free text
(e.g. "What was my last call with Jhon?") calls `resolve_account_name`.
"""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.db import crud


@dataclass
class AccountResolution:
    resolved: bool
    cust_id: str | None = None
    cust_name: str | None = None
    # populated only when disambiguation is required
    candidates: list[dict] | None = None
    clarification_prompt: str | None = None


def resolve_account_name(db: Session, name_mention: str, area: str) -> AccountResolution:
    """
    name_mention: whatever first-name / partial name the user said (e.g. "Jhon").
    area: the requesting employee's area, used to narrow the SQL search first.
    """
    first_name = name_mention.strip().split(" ")[0]

    # 1. Try scoped to the employee's own area first (SQL query as per spec).
    matches = crud.find_customers_by_first_name(db, first_name, area=area)

    # 2. If nothing in-area, broaden the search org-wide.
    if not matches:
        matches = crud.find_customers_by_first_name(db, first_name, area=None)

    if not matches:
        return AccountResolution(resolved=False, clarification_prompt=None)

    if len(matches) == 1:
        c = matches[0]
        return AccountResolution(resolved=True, cust_id=c.cust_id, cust_name=c.name)

    # Multiple matches (e.g. "Jhon Kamble" and "Jhon Shinde" in the same area)
    # -> ask the user to disambiguate, per spec.
    candidates = [{"cust_id": c.cust_id, "name": c.name, "area": c.area} for c in matches]
    last_names = ", ".join(c["name"].split(" ")[-1] for c in candidates)
    prompt = f"There are multiple '{first_name}' in {area} ({last_names}). Which one did you mean?"
    return AccountResolution(resolved=False, candidates=candidates, clarification_prompt=prompt)
