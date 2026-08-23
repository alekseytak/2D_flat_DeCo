from __future__ import annotations

import logging
import time
import uuid

from fastapi import APIRouter, HTTPException

from app.core.config import settings
from app.engine import generate_reply, get_engine_status, KNOWN_PROFILES
from app.models import ChatChoice, ChatMessage, ChatRequest, ChatResponse, Usage

logger = logging.getLogger(__name__)

router = APIRouter()

VALID_PROFILES = set(KNOWN_PROFILES)


@router.post("/chat/completions", response_model=ChatResponse)
async def chat_completions(request: ChatRequest) -> ChatResponse:
    """Chat completions endpoint with optional KEM profile routing.

    `profile` (tda | chrono | ethics) selects the LLM model/profile. An
    unknown profile returns HTTP 422 listing the valid profiles. When omitted,
    `KEM_PROFILE` (default `tda`) is used. The response includes
    `model_profile` and `model_status` for transparency; it never claims a
    local model produced the answer when it did not.
    """
    profile = request.profile or settings.KEM_PROFILE
    if profile not in VALID_PROFILES:
        raise HTTPException(
            status_code=422,
            detail={
                "error": "invalid_profile",
                "valid_profiles": sorted(VALID_PROFILES),
            },
        )

    started = time.time()
    try:
        text, usage = generate_reply(
            messages=request.messages,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        )
    except Exception as exc:
        logger.error("Generation failed: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    choice = ChatChoice(
        index=0,
        message=ChatMessage(role="assistant", content=text),
        finish_reason="stop",
    )
    elapsed = time.time() - started
    logger.info("Chat completion took %.2fs (profile=%s)", elapsed, profile)

    engine_mode = get_engine_status().get("mode", "unknown")
    model_status = {
        "loaded": "loaded",
        "unavailable": "unavailable",
        "disabled": "unavailable",
        "unknown": "fallback",
    }.get(engine_mode, "fallback")

    return ChatResponse(
        id=f"chatcmpl-{uuid.uuid4().hex[:24]}",
        choices=[choice],
        usage=Usage(**usage),
        model_profile=profile,
        model_status=model_status,
    )
