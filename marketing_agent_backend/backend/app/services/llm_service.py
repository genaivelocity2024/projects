"""
Single choke-point for every LLM call in the system ("LLM API CALL / Query
formation and Response generation" box that recurs across Dia.1). Every tool
imports `llm_complete` / `llm_complete_json` instead of touching the SDK
directly, so provider/model can be swapped centrally.
"""
from __future__ import annotations

import json
import logging

from anthropic import Anthropic

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

_client: Anthropic | None = None


def _get_client() -> Anthropic:
    global _client
    if _client is None:
        _client = Anthropic(api_key=settings.anthropic_api_key)
    return _client


def llm_complete(system_prompt: str, user_prompt: str, max_tokens: int = 800) -> str:
    """Free-form text completion (response generation)."""
    client = _get_client()
    resp = client.messages.create(
        model=settings.llm_model,
        max_tokens=max_tokens,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )
    return "".join(block.text for block in resp.content if block.type == "text").strip()


def llm_complete_json(system_prompt: str, user_prompt: str, max_tokens: int = 500) -> dict:
    """
    Structured completion for query formation / intent classification.
    Instructs the model to return ONLY JSON, then parses it defensively.
    """
    strict_system = (
        system_prompt
        + "\n\nRespond with ONLY a valid JSON object. No prose, no markdown fences."
    )
    raw = llm_complete(strict_system, user_prompt, max_tokens=max_tokens)
    cleaned = raw.strip().strip("`")
    if cleaned.lower().startswith("json"):
        cleaned = cleaned[4:].strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        logger.warning("LLM did not return valid JSON, raw=%r", raw)
        return {}
