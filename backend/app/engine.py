from __future__ import annotations

import json
import logging
import os
import ssl
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Sequence

from app.core.config import settings
from app.models import ChatMessage

logger = logging.getLogger(__name__)


_CERT_CANDIDATES = (
    "/etc/ssl/cert.pem",  # macOS system store (Apple)
    "/etc/pki/tls/certs/ca-bundle.crt",  # RHEL/CentOS
    "/etc/ssl/certs/ca-certificates.crt",  # Debian/Ubuntu
)


def _make_ssl_context() -> ssl.SSLContext:
    """Build an SSL context that trusts a known-good CA bundle."""
    context = ssl.create_default_context()
    try:
        import certifi  # noqa: PLC0415

        _cert_candidates = _CERT_CANDIDATES + (certifi.where(),)
    except Exception:
        _cert_candidates = _CERT_CANDIDATES

    for path in _cert_candidates:
        if path and os.path.exists(path):
            try:
                context.load_verify_locations(cafile=path)
                return context
            except Exception:
                continue
    return context


def _unavailable_usage() -> dict:
    """Token usage when no measurement is available (all zeros)."""
    return {
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "total_tokens": 0,
        "source": "unavailable",
    }


def check_dependencies() -> dict[str, bool]:
    """Check availability of optional runtime dependencies."""
    deps: dict[str, bool] = {"tda_pipeline": True}
    try:
        import litert_lm  # noqa: F401

        deps["litert_lm"] = True
    except ImportError:
        deps["litert_lm"] = False
    try:
        import llama_cpp  # noqa: F401

        deps["gguf"] = True
    except ImportError:
        deps["gguf"] = False
    return deps


# KEM profile -> .litertlm filename mapping.
KNOWN_PROFILES: dict[str, str] = {
    "tda": "qwen3-0.6b-kem-tda.litertlm",
    "chrono": "qwen3-0.6b-kem-chrono.litertlm",
    "ethics": "qwen3-0.6b-kem-ethics.litertlm",
}

DEFAULT_SYSTEM_PROMPT = (
    "You are a scientific assistant specialized in topological data analysis, "
    "2D materials, KEM, and flatness metrics. Be concise and exact."
)


def resolve_litertlm_path(profile: str | None = None) -> Path:
    """Resolve the `.litertlm` model path for a KEM profile.

    Resolution priority:
      1. `KEM_LITERTLM_ENABLED=false` -> raise `RuntimeError` (LiteRT disabled).
      2. `KEM_LITERTLM_PATH` (explicit) -> highest priority, used as-is.
      3. `KEM_LITERTLM_BASE`/<profile file> -> when a base dir is configured.
      4. project-root-relative default -> `<project>/<KNOWN_PROFILES[profile]>`.

    Unknown profiles raise `ValueError` (no silent fallback to `tda`).
    Does NOT load the model.
    """
    profile = (profile or settings.KEM_PROFILE).strip().lower()
    if profile not in KNOWN_PROFILES:
        raise ValueError(
            f"Unknown KEM profile {profile!r}; expected one of {sorted(KNOWN_PROFILES)}"
        )
    if not settings.KEM_LITERTLM_ENABLED:
        raise RuntimeError("LiteRT-LM is disabled (KEM_LITERTLM_ENABLED=false)")
    explicit = (settings.KEM_LITERTLM_PATH or "").strip()
    if explicit:
        return Path(os.path.expanduser(explicit))
    base = (settings.KEM_LITERTLM_BASE or "").strip()
    if not base:
        base = str(Path(__file__).resolve().parent.parent.parent)
    return Path(os.path.expanduser(base)) / KNOWN_PROFILES[profile]


class _Engine:
    def __init__(self) -> None:
        self._litertlm_path: Path | None = None
        self._profile: str | None = None
        self._engine = None
        self._load_attempted = False
        self._load_failed = False
        self._load_error: str | None = None
        self._status = "unavailable"
        self._anthropic_checked = False
        self._anthropic_available = False
        self._gguf_model = None
        self._gguf_path = None

    def _ensure_loaded(self) -> None:
        if self._load_attempted:
            return
        self._load_attempted = True

        if not settings.KEM_LITERTLM_ENABLED:
            self._load_failed = True
            self._load_error = "LiteRT-LM disabled (KEM_LITERTLM_ENABLED=false)"
            self._status = "disabled"
            logger.info("LiteRT-LM is disabled via settings")
            return

        try:
            import litert_lm  # noqa: F401
        except Exception as exc:
            self._load_failed = True
            self._load_error = f"litert-lm import failed: {exc}"
            self._status = "unavailable"
            logger.warning("LiteRT-LM is not available: %s", exc)
            return

        # Resolve model path via profile-aware resolver (no silent fallback).
        try:
            self._litertlm_path = resolve_litertlm_path(self._profile)
        except (ValueError, RuntimeError) as exc:
            self._load_failed = True
            self._load_error = str(exc)
            self._status = "unavailable"
            logger.warning("LiteRT-LM model path unresolved: %s", exc)
            return

        if not self._litertlm_path or not os.path.exists(self._litertlm_path):
            self._load_failed = True
            self._load_error = f"model file not found: {self._litertlm_path}"
            self._status = "unavailable"
            logger.warning("LiteRT-LM model file not found: %s", self._litertlm_path)
            return

        self._engine = True
        self._status = "loaded"
        logger.info("LiteRT-LM model resolved at %s", self._litertlm_path)

        # GGUF (llama.cpp) — local on-device model
        if settings.GGUF_ENABLED:
            gguf_path = os.path.expanduser(settings.KEM_GGUF_PATH)
            if gguf_path and not os.path.isabs(gguf_path):
                # Resolve project-relative defaults independently of the
                # process working directory. Explicit absolute env overrides
                # remain untouched.
                project_root = Path(__file__).resolve().parents[2]
                gguf_path = str(project_root / gguf_path)
            if gguf_path and os.path.exists(gguf_path):
                try:
                    from llama_cpp import Llama

                    self._gguf_model = Llama(
                        model_path=gguf_path,
                        n_ctx=2048,
                        n_gpu_layers=0,
                        verbose=False,
                    )
                    self._gguf_path = gguf_path
                    logger.info("GGUF model loaded from %s", gguf_path)
                except Exception as exc:  # noqa: BLE001
                    self._gguf_model = None
                    logger.warning("GGUF model load failed: %s", exc)
            else:
                logger.info("GGUF model path not found: %s", gguf_path)

    def status(self) -> dict:
        """Report LiteRT engine mode: disabled | unavailable | loaded | unknown."""
        if not settings.KEM_LITERTLM_ENABLED:
            return {"litert_lm": False, "mode": "disabled"}
        if self._load_failed:
            return {
                "litert_lm": False,
                "mode": "unavailable",
                "detail": self._load_error,
            }
        if self._engine is True:
            return {"litert_lm": True, "mode": "loaded"}
        return {"litert_lm": False, "mode": "unknown"}

    def _check_anthropic(self) -> bool:
        """Check if Anthropic API is configured and available."""
        if self._anthropic_checked:
            return self._anthropic_available
        self._anthropic_checked = True

        if not settings.ANTHROPIC_ENABLED:
            logger.info("Anthropic API is disabled via settings")
            return False

        if not settings.ANTHROPIC_API_KEY:
            logger.warning("Anthropic API key not configured")
            return False

        self._anthropic_available = True
        logger.info("Anthropic API is configured and will be used as primary model")
        return True

    def generate(
        self,
        messages: Sequence[ChatMessage],
        temperature: float = 0.7,
        max_tokens: int = 256,
        profile: str | None = None,
    ) -> tuple[str, dict]:
        self._profile = profile or settings.KEM_PROFILE
        # Try Anthropic API first (primary model)
        if self._check_anthropic():
            try:
                return _generate_anthropic(messages, temperature, max_tokens)
            except Exception as exc:
                logger.warning("Anthropic API call failed, falling back: %s", exc)

        # Fall back to LiteRT-LM
        self._ensure_loaded()
        if self._engine is True:
            try:
                return _generate_litertlm(
                    messages, temperature, max_tokens, self._litertlm_path
                )
            except Exception as exc:
                logger.warning("LiteRT-LM generation failed, falling back: %s", exc)

        # On-device GGUF (llama.cpp) runtime
        if self._gguf_model is not None:
            try:
                return _generate_gguf(
                    messages, temperature, max_tokens, self._gguf_model
                )
            except Exception as exc:  # noqa: BLE001
                logger.warning("GGUF generation failed, falling back: %s", exc)

        # Final fallback
        return _generate_fallback(messages, temperature, max_tokens)


def _generate_anthropic(
    messages: Sequence[ChatMessage],
    temperature: float,
    max_tokens: int,
) -> tuple[str, dict]:
    """Generate response using Anthropic-compatible API (stdlib urllib)."""
    url = f"{settings.ANTHROPIC_API_BASE_URL.rstrip('/')}/v1/messages"

    # Extract system prompt if present
    system_prompt = None
    anthropic_messages: list[dict[str, str]] = []
    for m in messages:
        if m.role == "system":
            system_prompt = m.content
        else:
            anthropic_messages.append({"role": m.role, "content": m.content})

    if not anthropic_messages:
        return "[fallback] No user message provided.", 0

    payload: dict[str, Any] = {
        "model": settings.ANTHROPIC_MODEL,
        "max_tokens": max_tokens,
        "messages": anthropic_messages,
        "temperature": temperature,
    }
    if system_prompt:
        payload["system"] = system_prompt

    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "x-api-key": settings.ANTHROPIC_API_KEY,
            "anthropic-version": settings.ANTHROPIC_API_VERSION,
            "content-type": "application/json",
        },
    )

    ssl_context = _make_ssl_context()
    started = time.time()
    try:
        with urllib.request.urlopen(req, timeout=60, context=ssl_context) as resp:
            raw = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"Anthropic API HTTP {exc.code}: {body}") from exc
    elapsed = time.time() - started

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        raise RuntimeError(
            f"Anthropic API returned invalid JSON: {raw[:500]}"
        ) from None

    content = ""
    try:
        if isinstance(parsed.get("content"), list) and parsed["content"]:
            content = parsed["content"][0].get("text", "")
        usage = parsed.get("usage") or {}
        prompt_tokens = int(usage.get("input_tokens", 0))
        completion_tokens = int(usage.get("output_tokens", 0))
        usage_info = {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "source": "provider",
        }
    except Exception:
        content = str(parsed)
        usage_info = _unavailable_usage()

    logger.info("Anthropic API inference took %.2fs", elapsed)
    return content, usage_info


def _messages_to_prompt(messages: Sequence[ChatMessage]) -> str:
    parts: list[str] = []
    for m in messages:
        if m.role == "system":
            parts.append(f"<system>\n{m.content}\n</system>")
        elif m.role == "user":
            parts.append(f"<user>{m.content}</user>")
        elif m.role == "assistant":
            parts.append(f"<assistant>{m.content}</assistant>")
    parts.append("<assistant>")
    return "\n".join(parts)


def _generate_litertlm(
    messages: Sequence[ChatMessage],
    temperature: float,
    max_tokens: int,
    litertlm_path: str | None = None,
) -> tuple[str, dict]:
    import litert_lm  # type: ignore

    prompt = _messages_to_prompt(messages)
    if not litertlm_path:
        raise FileNotFoundError("LiteRT-LM model path was not resolved")
    path = os.path.expanduser(str(litertlm_path))
    if not os.path.exists(path):
        raise FileNotFoundError(f".litertlm file not found: {path}")

    started = time.time()
    with litert_lm.Engine(path) as engine:
        with engine.create_conversation() as conversation:
            response = conversation.send_message(
                prompt,
                max_new_tokens=max_tokens,
                temperature=temperature,
            )
    elapsed = time.time() - started
    content = _extract_text(response)
    logger.info("LiteRT-LM inference took %.2fs", elapsed)
    # litert_lm Engine API does not expose token counts; report unavailable.
    return content, _unavailable_usage()


def _extract_text(response: dict[str, Any]) -> str:
    try:
        return response["content"][0]["text"]
    except Exception:
        return str(response)


def _generate_gguf(
    messages: Sequence[ChatMessage],
    temperature: float,
    max_tokens: int,
    model: Any,
) -> tuple[str, dict]:
    """Generate a response using a local GGUF model via llama.cpp."""
    chat_messages = [
        {"role": m.role, "content": m.content}
        for m in messages
        if m.role in ("system", "user", "assistant")
    ]
    started = time.time()
    resp = model.create_chat_completion(
        messages=chat_messages,
        max_tokens=max_tokens,
        temperature=temperature,
    )
    elapsed = time.time() - started
    content = resp["choices"][0]["message"]["content"]
    usage = resp.get("usage") or {}
    if usage:
        prompt_tokens = int(usage.get("prompt_tokens", 0))
        completion_tokens = int(usage.get("completion_tokens", 0))
        usage_info = {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "source": "provider",
        }
    else:
        usage_info = _unavailable_usage()
    logger.info("GGUF inference took %.2fs", elapsed)
    return content, usage_info


def _generate_fallback(
    messages: Sequence[ChatMessage],
    temperature: float,
    max_tokens: int,
) -> tuple[str, dict]:
    last = next((m for m in reversed(messages) if m.role == "user"), None)
    text = (
        "[fallback] No model available. "
        "Configure ANTHROPIC_API_KEY or set KEM_LITERTLM_PATH to a valid .litertlm and install litert-lm. "
        f"Your last message was: {(last.content if last else '')[:120]}"
    )
    return text, _unavailable_usage()


_engine = _Engine()


def generate_reply(
    messages: Sequence[ChatMessage],
    temperature: float = 0.7,
    max_tokens: int = 256,
    profile: str | None = None,
) -> tuple[str, dict]:
    return _engine.generate(
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
        profile=profile,
    )


def get_engine_status() -> dict:
    """Return LiteRT engine status (disabled | unavailable | loaded | unknown)."""
    return _engine.status()
