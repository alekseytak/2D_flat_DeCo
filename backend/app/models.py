from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field, computed_field


class ChatMessage(BaseModel):
    role: str = Field(..., description="Message role: user or assistant")
    content: str = Field(..., description="Message content")


class ChatRequest(BaseModel):
    model: Optional[str] = Field(None, description="Model identifier")
    messages: list[ChatMessage] = Field(..., description="Conversation messages")
    temperature: float = Field(0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(256, ge=1, le=4096)
    stream: bool = False
    profile: Optional[str] = Field(
        None,
        description="KEM profile selector: tda | chrono | ethics. "
        "When omitted, KEM_PROFILE (default tda) is used.",
    )


class ChatChoice(BaseModel):
    index: int
    message: ChatMessage
    finish_reason: str


class Usage(BaseModel):
    """Token usage accounting for a chat completion.

    `source` documents where the numbers came from:
      - "provider":   tokens measured by the LLM provider API (e.g. Anthropic).
      - "estimated":  computed locally by an explicit, documented method.
      - "unavailable": tokens were NOT measured; numeric fields are 0.
    """

    prompt_tokens: int = Field(0, description="Prompt tokens consumed")
    completion_tokens: int = Field(0, description="Completion tokens produced")
    source: str = Field(
        "unavailable",
        description="Origin of the token counts: provider | estimated | unavailable",
    )

    @computed_field
    @property
    def total_tokens(self) -> int:
        """Total tokens = prompt + completion (always derived)."""
        return self.prompt_tokens + self.completion_tokens


class ChatResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    choices: list[ChatChoice]
    usage: Usage
    model_profile: str | None = Field(
        None, description="KEM profile used for this request (tda | chrono | ethics)"
    )
    model_status: str | None = Field(
        None,
        description="LLM backend status for this request: loaded | fallback | unavailable",
    )
