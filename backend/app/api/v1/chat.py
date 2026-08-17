from __future__ import annotations

import logging
import time
import uuid

from fastapi import APIRouter, HTTPException

from app.models import ChatChoice, ChatMessage, ChatRequest, ChatResponse
from app.engine import generate_reply

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/chat/completions", response_model=ChatResponse)
async def chat_completions(request: ChatRequest) -> ChatResponse:
    """Chat completions endpoint. Falls back to placeholder if LiteRT-LM is unavailable."""
    started = time.time()
    try:
        text, tokens_used = generate_reply(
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
    logger.info("Chat completion took %.2fs", elapsed)
    return ChatResponse(
        id=f"chatcmpl-{uuid.uuid4().hex[:24]}",
        choices=[choice],
        usage={
            "prompt_tokens": tokens_used,
            "completion_tokens": tokens_used,
            "total_tokens": tokens_used * 2,
        },
    )
