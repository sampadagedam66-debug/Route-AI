"""Tests for resilient Gemini service error handling and retries."""

from types import SimpleNamespace
import pytest

from backend.models.schemas import VoiceExtraction
from backend.services import gemini_service


def test_missing_api_key_raises(monkeypatch):
    monkeypatch.setattr(gemini_service, "get_secret", lambda k, d=None: None)
    with pytest.raises(gemini_service.MissingKeyError):
        gemini_service.generate_text("hello")


def test_empty_response_raises(monkeypatch):
    monkeypatch.setattr(gemini_service, "get_secret", lambda k, d=None: "fake-key" if k == "GEMINI_API_KEY" else d)

    class _FakeModels:
        def generate_content(self, **kwargs):
            return SimpleNamespace(text="   ")

    class _FakeClient:
        models = _FakeModels()

    monkeypatch.setattr(gemini_service, "_build_client", lambda key: _FakeClient())
    with pytest.raises(gemini_service.EmptyResponseError):
        gemini_service.generate_text("hello")


def test_malformed_json_raises(monkeypatch):
    monkeypatch.setattr(gemini_service, "_call_with_retry", lambda **kwargs: "not valid json")
    with pytest.raises(gemini_service.MalformedResponseError):
        gemini_service.generate_structured("prompt", VoiceExtraction)


def test_rate_limit_retries_and_raises_quota_error(monkeypatch):
    monkeypatch.setattr(gemini_service, "get_secret", lambda k, d=None: "fake-key" if k == "GEMINI_API_KEY" else d)
    monkeypatch.setattr(gemini_service.time, "sleep", lambda s: None)

    calls = {"count": 0}

    class _RateLimitExc(Exception):
        code = 429

    class _FakeModels:
        def generate_content(self, **kwargs):
            calls["count"] += 1
            raise _RateLimitExc("429 RESOURCE_EXHAUSTED")

    class _FakeClient:
        models = _FakeModels()

    monkeypatch.setattr(gemini_service, "_build_client", lambda key: _FakeClient())
    with pytest.raises(gemini_service.QuotaError):
        gemini_service.generate_text("hello")
    assert calls["count"] == gemini_service.GEMINI_MAX_RETRIES
