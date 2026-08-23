from __future__ import annotations

import pytest

from app.core.config import settings


FALLBACK_USAGE = {
    "prompt_tokens": 0,
    "completion_tokens": 0,
    "source": "unavailable",
}


@pytest.fixture
def chat_body():
    return {
        "messages": [{"role": "user", "content": "Explain H1 persistence"}],
        "temperature": 0.7,
        "max_tokens": 64,
    }


class TestProfileRouting:
    def test_default_profile_is_configured(self, client, chat_body):
        with pytest.MonkeyPatch().context() as mp:
            mp.setattr(
                "app.api.v1.chat.generate_reply",
                lambda *a, **k: ("[fallback] hi", dict(FALLBACK_USAGE)),
            )
            resp = client.post("/v1/chat/completions", json=chat_body)
        assert resp.status_code == 200
        data = resp.json()
        assert data["model_profile"] == settings.KEM_PROFILE

    def test_explicit_tda_profile(self, client, chat_body):
        with pytest.MonkeyPatch().context() as mp:
            mp.setattr(
                "app.api.v1.chat.generate_reply",
                lambda *a, **k: ("[fallback] hi", dict(FALLBACK_USAGE)),
            )
            body = {**chat_body, "profile": "tda"}
            resp = client.post("/v1/chat/completions", json=body)
        assert resp.status_code == 200
        assert resp.json()["model_profile"] == "tda"

    def test_valid_chrono_falls_back_honestly(self, client, chat_body):
        with pytest.MonkeyPatch().context() as mp:
            mp.setattr(
                "app.api.v1.chat.generate_reply",
                lambda *a, **k: ("[fallback] chrono", dict(FALLBACK_USAGE)),
            )
            body = {**chat_body, "profile": "chrono"}
            resp = client.post("/v1/chat/completions", json=body)
        assert resp.status_code == 200
        data = resp.json()
        assert data["model_profile"] == "chrono"
        assert data["model_status"] in {"loaded", "fallback", "unavailable"}

    def test_invalid_profile_returns_422(self, client, chat_body):
        body = {**chat_body, "profile": "bogus"}
        resp = client.post("/v1/chat/completions", json=body)
        assert resp.status_code == 422
        detail = resp.json()["detail"]
        assert detail["error"] == "invalid_profile"
        assert "tda" in detail["valid_profiles"]
        assert "chrono" in detail["valid_profiles"]
        assert "ethics" in detail["valid_profiles"]

    def test_response_schema_stable(self, client, chat_body):
        with pytest.MonkeyPatch().context() as mp:
            mp.setattr(
                "app.api.v1.chat.generate_reply",
                lambda *a, **k: ("[fallback] hi", dict(FALLBACK_USAGE)),
            )
            resp = client.post("/v1/chat/completions", json=chat_body)
        assert resp.status_code == 200
        data = resp.json()
        # new optional metadata present, existing shape intact
        assert "model_profile" in data
        assert "model_status" in data
        assert data["object"] == "chat.completion"
        assert "choices" in data and len(data["choices"]) >= 1
        assert "usage" in data
