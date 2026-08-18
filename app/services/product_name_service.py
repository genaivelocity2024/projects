"""
"Product name service — Identify product_id based on the product name from
the question."
"""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.db.models import Product


@dataclass
class ProductResolution:
    resolved: bool
    prod_id: str | None = None
    prod_name: str | None = None
    candidates: list[dict] | None = None


def resolve_product_name(db: Session, question: str) -> ProductResolution:
    """
    Naive substring match against PRODUCT.name for every product in the org;
    in production replace with an LLM extraction step (name -> canonical
    product) followed by this same DB lookup for the id.
    """
    products = db.query(Product).all()
    question_lower = question.lower()

    matches = [p for p in products if p.name.lower() in question_lower]

    if not matches:
        return ProductResolution(resolved=False)
    if len(matches) == 1:
        p = matches[0]
        return ProductResolution(resolved=True, prod_id=p.prod_id, prod_name=p.name)

    candidates = [{"prod_id": p.prod_id, "name": p.name, "version": p.version} for p in matches]
    return ProductResolution(resolved=False, candidates=candidates)
