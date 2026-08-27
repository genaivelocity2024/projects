"""
Thin, reusable data-access helpers. Tools call these instead of writing raw
ORM queries inline, so access-control (product-scope filtering) is enforced
in exactly one place.
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.db.models import Employee, Customer, Interaction, LogEntry, Order


# ---------- LOGS ----------

def create_log(db: Session, *, req_id: str, session_id: str, question: str, payload: str) -> LogEntry:
    entry = LogEntry(
        req_id=req_id,
        session_id=session_id,
        question=question,
        payload=payload,
        date_time=datetime.utcnow(),
        status="RECEIVED",
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def update_log(db: Session, req_id: str, **fields) -> Optional[LogEntry]:
    entry = db.get(LogEntry, req_id)
    if not entry:
        return None
    for key, value in fields.items():
        setattr(entry, key, value)
    db.commit()
    db.refresh(entry)
    return entry


def get_recent_session_logs(db: Session, session_id: str, limit: int = 5) -> list[LogEntry]:
    return (
        db.query(LogEntry)
        .filter(LogEntry.session_id == session_id)
        .order_by(desc(LogEntry.date_time))
        .limit(limit)
        .all()
    )


# ---------- EMPLOYEE ----------

def get_employee(db: Session, emp_id: str) -> Optional[Employee]:
    return db.get(Employee, emp_id)


# ---------- CUSTOMER (used by Account Name Service) ----------

def find_customers_by_first_name(db: Session, first_name: str, area: str | None = None) -> list[Customer]:
    q = db.query(Customer).filter(Customer.name.ilike(f"{first_name}%"))
    if area:
        q = q.filter(Customer.area == area)
    return q.all()


# ---------- INTERACTIONS ----------

def get_last_interaction(db: Session, emp_id: str, contact_name: str | None = None) -> Optional[Interaction]:
    q = db.query(Interaction).filter(Interaction.emp_id == emp_id)
    if contact_name:
        q = q.filter(Interaction.int_name.ilike(f"%{contact_name}%"))
    return q.order_by(desc(Interaction.int_date_time)).first()


def get_monthly_interactions(db: Session, emp_id: str, year: int, month: int) -> list[Interaction]:
    return (
        db.query(Interaction)
        .filter(
            Interaction.emp_id == emp_id,
            Interaction.int_date_time >= datetime(year, month, 1),
        )
        .all()
    )


def get_monthly_orders(db: Session, emp_id: str, year: int, month: int) -> list[Order]:
    return (
        db.query(Order)
        .filter(
            Order.emp_id == emp_id,
            Order.date >= datetime(year, month, 1),
        )
        .all()
    )


def record_interaction(db: Session, *, int_id: str, emp_id: str, int_name: str,
                        int_type: str, product: str, details: str, status: str) -> Interaction:
    row = Interaction(
        int_id=int_id,
        emp_id=emp_id,
        int_name=int_name,
        int_date_time=datetime.utcnow(),
        int_type=int_type,
        product=product,
        details=details,
        status=status,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row
