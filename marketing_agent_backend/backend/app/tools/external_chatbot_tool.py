"""
"External chatbot: Routing queries to externally available bots (eg. Ticket
generation)" (1e).
"""
from __future__ import annotations

import httpx

from app.core.config import get_settings

settings = get_settings()


async def run(*, emp_id: str, question: str, area: str) -> dict:
    payload = {"employee_id": emp_id, "area": area, "message": question}
    headers = {"Authorization": f"Bearer {settings.external_bot_api_key}"}

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(settings.external_bot_url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
        return {
            "answer": data.get("message", "Your request has been routed to support."),
            "ticket_id": data.get("ticket_id"),
        }
    except httpx.HTTPError as exc:
        return {"answer": "I couldn't reach the external support system right now. Please try again shortly.",
                "error": str(exc)}
