"""Resilient Google Gemini API service layer with retries, timeouts, and typed errors."""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Optional, Type, TypeVar

import httpx
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import BaseModel

from config.settings import (
    DEFAULT_GEMINI_MODEL,
    GEMINI_MAX_RETRIES,
    GEMINI_TIMEOUT_SECONDS,
    get_secret,
    logger,
)

T = TypeVar("T", bound=BaseModel)


class GeminiServiceError(Exception):
    """Base user-safe exception for Gemini failures."""

    def __init__(self, user_message: str, code: str = "gemini_error") -> None:
        super().__init__(user_message)
        self.user_message = user_message
        self.code = code


class MissingKeyError(GeminiServiceError):
    pass


class AuthError(GeminiServiceError):
    pass


class ModelAccessError(GeminiServiceError):
    pass


class QuotaError(GeminiServiceError):
    pass


class NetworkError(GeminiServiceError):
    pass


class EmptyResponseError(GeminiServiceError):
    pass


class MalformedResponseError(GeminiServiceError):
    pass


def is_api_key_configured() -> bool:
    """Return True if a non-empty GEMINI_API_KEY is available."""
    return bool(get_secret("GEMINI_API_KEY"))


def _build_client(api_key: str) -> genai.Client:
    """Create a configured Gemini client with request timeout."""
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=GEMINI_TIMEOUT_SECONDS * 1000),
    )


def _classify_api_error(exc: Exception) -> tuple[GeminiServiceError, bool]:
    """Map SDK/network exceptions to user-safe errors and whether retry is safe."""
    if isinstance(exc, (httpx.TimeoutException, TimeoutError)):
        return (
            NetworkError(
                "Gemini took too long to respond. Please try again in a moment.",
                code="timeout",
            ),
            True,
        )
    if isinstance(exc, (httpx.ConnectError, httpx.NetworkError, ConnectionError)):
        return (
            NetworkError(
                "Could not reach the Gemini service. Check your internet connection and retry.",
                code="network",
            ),
            True,
        )

    status_code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    msg_lower = str(exc).lower()

    if status_code in (401,) or "api key not valid" in msg_lower or "invalid api key" in msg_lower:
        return (
            AuthError(
                "Your GEMINI_API_KEY appears invalid. Please verify it in .env or Streamlit Secrets.",
                code="invalid_key",
            ),
            False,
        )
    if status_code == 403 or "permission" in msg_lower or "forbidden" in msg_lower:
        return (
            ModelAccessError(
                "API key does not have access to this Gemini model or project.",
                code="forbidden",
            ),
            False,
        )
    if status_code == 404 or "not found" in msg_lower:
        return (
            ModelAccessError(
                f"Configured Gemini model '{DEFAULT_GEMINI_MODEL}' was not found or is unavailable.",
                code="model_not_found",
            ),
            False,
        )
    if status_code == 429 or "quota" in msg_lower or "rate limit" in msg_lower or "resource_exhausted" in msg_lower:
        return (
            QuotaError(
                "Gemini rate limit or API quota reached. Wait a few seconds and try again.",
                code="rate_limit",
            ),
            True,
        )
    if isinstance(exc, genai_errors.ServerError) or (status_code and int(status_code) >= 500):
        return (
            NetworkError(
                "Gemini servers are temporarily busy. Please retry shortly.",
                code="server_error",
            ),
            True,
        )
    if isinstance(exc, genai_errors.APIError):
        return (
            GeminiServiceError(
                "Gemini could not process that request. Please adjust your input and retry.",
                code="api_error",
            ),
            False,
        )
    return (
        GeminiServiceError(
            "An unexpected error occurred while contacting Gemini.",
            code="unexpected",
        ),
        False,
    )


def _call_with_retry(
    contents: Any,
    config: Optional[types.GenerateContentConfig] = None,
    model: Optional[str] = None,
) -> str:
    """Execute generate_content with bounded exponential backoff retries."""
    api_key = get_secret("GEMINI_API_KEY")
    if not api_key:
        raise MissingKeyError(
            "GEMINI_API_KEY is not configured. Add it to .env or Streamlit Secrets to enable live AI.",
            code="missing_key",
        )

    target_model = model or get_secret("GEMINI_MODEL", DEFAULT_GEMINI_MODEL) or DEFAULT_GEMINI_MODEL
    client = _build_client(api_key)

    last_error: Optional[GeminiServiceError] = None
    for attempt in range(1, GEMINI_MAX_RETRIES + 1):
        try:
            response = client.models.generate_content(
                model=target_model,
                contents=contents,
                config=config,
            )
            text = getattr(response, "text", None)
            if not text or not text.strip():
                raise EmptyResponseError(
                    "Gemini returned an empty response. Please try again with clearer trip details.",
                    code="empty_response",
                )
            return text.strip()
        except EmptyResponseError:
            raise
        except Exception as exc:
            mapped, retryable = _classify_api_error(exc)
            last_error = mapped
            logger.warning(
                "Gemini call failed (attempt %d/%d, code=%s): %s",
                attempt,
                GEMINI_MAX_RETRIES,
                mapped.code,
                type(exc).__name__,
            )
            if not retryable or attempt == GEMINI_MAX_RETRIES:
                raise mapped from exc
            time.sleep(1.5 * (2 ** (attempt - 1)))

    assert last_error is not None
    raise last_error


def generate_text(prompt: str, temperature: float = 0.7) -> str:
    """Generate plain or markdown text from Gemini."""
    cfg = types.GenerateContentConfig(temperature=temperature)
    return _call_with_retry(contents=prompt, config=cfg)


def generate_structured(
    prompt: str,
    schema: Type[T],
    temperature: float = 0.5,
) -> T:
    """Generate a validated Pydantic object from Gemini using JSON schema output."""
    cfg = types.GenerateContentConfig(
        temperature=temperature,
        response_mime_type="application/json",
        response_schema=schema,
    )
    raw_text = _call_with_retry(contents=prompt, config=cfg)

    # Strip accidental markdown code fences if present
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.startswith("json"):
            cleaned = cleaned[4:].strip()

    try:
        data = json.loads(cleaned)
        return schema.model_validate(data)
    except Exception as exc:
        logger.warning("Failed to parse structured Gemini JSON: %s", type(exc).__name__)
        raise MalformedResponseError(
            "Gemini returned an unexpected format. Please retry generating your plan.",
            code="malformed_json",
        ) from exc


def generate_chat_reply(
    system_context: str,
    history: List[Dict[str, str]],
    user_message: str,
) -> str:
    """Generate a context-aware Trip Companion reply."""
    transcript_lines = [system_context, "\nRecent Conversation:"]
    for msg in history[-8:]:
        role = "Traveler" if msg.get("role") == "user" else "Route AI"
        transcript_lines.append(f"{role}: {msg.get('content', '')}")
    transcript_lines.append(f"Traveler: {user_message}")
    transcript_lines.append("Route AI:")
    return generate_text("\n".join(transcript_lines), temperature=0.6)


def transcribe_and_extract_voice(
    audio_bytes: bytes,
    mime_type: str,
    schema: Type[T],
) -> T:
    """Send recorded audio to Gemini for transcription and trip preference extraction."""
    instruction = (
        "Listen to this traveler's voice note carefully. "
        "1) Provide an accurate transcript. "
        "2) Extract starting_city, destination, duration_days, budget_inr (convert mentions like '30k' to 30000), "
        "traveler_count, travel_style, and interests ONLY if explicitly mentioned. "
        "3) Do NOT invent or assume missing details; list any missing essential fields "
        "(from: starting_city, destination, duration_days, budget_inr, traveler_count) in missing_fields."
    )
    audio_part = types.Part.from_bytes(data=audio_bytes, mime_type=mime_type)
    cfg = types.GenerateContentConfig(
        temperature=0.2,
        response_mime_type="application/json",
        response_schema=schema,
    )
    raw_text = _call_with_retry(contents=[instruction, audio_part], config=cfg)
    try:
        return schema.model_validate(json.loads(raw_text))
    except Exception as exc:
        raise MalformedResponseError(
            "Could not extract structured trip details from the audio. Please try speaking again or type your details.",
            code="voice_parse_error",
        ) from exc
