from fastapi import APIRouter, UploadFile, File, Form

from app.tools.image_processing_tool import extract_from_image

router = APIRouter()


@router.post("/image", summary="Stage 2a: image upload -> extracted text stored for conversation")
async def process_image(file: UploadFile = File(...), session_id: str = Form(...)):
    image_bytes = await file.read()
    extracted_text = extract_from_image(image_bytes, media_type=file.content_type or "image/png")

    # In production: persist `extracted_text` against the session (e.g. LOGS.memory
    # or a dedicated session-memory store) so the next /chat call for this
    # session_id can reference it via the Follow-up Tool.
    return {
        "session_id": session_id,
        "extracted_text": extracted_text,
        "note": "Send this text (or a follow-up question about it) to /api/v1/chat with the same session_id.",
    }
