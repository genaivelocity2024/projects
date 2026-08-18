"""
"Image processing tool: based on image uploaded, it will read and store data
for further conversation" (Stage 2a).

Uses the Anthropic API's native image understanding, then stores the
extracted text as session memory so later chat turns can reference it
(handled by the Follow-up Tool reading LOGS.memory).
"""
from __future__ import annotations

import base64

from anthropic import Anthropic

from app.core.config import get_settings

settings = get_settings()

SYSTEM_PROMPT = """Extract all readable text and describe any relevant sales
artifacts (product names, order forms, business cards, whiteboards) from
this image. Be concise and structured."""


def extract_from_image(image_bytes: bytes, media_type: str = "image/png") -> str:
    client = Anthropic(api_key=settings.anthropic_api_key)
    b64 = base64.b64encode(image_bytes).decode("utf-8")

    resp = client.messages.create(
        model=settings.llm_model,
        max_tokens=600,
        system=SYSTEM_PROMPT,
        messages=[{
            "role": "user",
            "content": [
                {"type": "image", "source": {"type": "base64", "media_type": media_type, "data": b64}},
                {"type": "text", "text": "Extract and summarise the content of this image."},
            ],
        }],
    )
    return "".join(block.text for block in resp.content if block.type == "text").strip()
