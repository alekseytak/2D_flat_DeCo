from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings


def _gguf_available() -> bool:
    try:
        import llama_cpp  # noqa: F401
    except ImportError:
        return False
    path = os.path.expanduser(settings.KEM_GGUF_PATH)
    return bool(path) and os.path.exists(path)


class TestHealthEndpoint:
    """Tests for the health check endpoint."""

    def test_health_returns_ok(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "tda_pipeline" in data
        assert "litert_lm" in data
        assert "gguf" in data

    def test_health_includes_app_info(self, client):
        response = client.get("/health")
        data = response.json()
        assert "app_name" in data
        assert "app_version" in data


class TestChatCompletions:
    """Tests for the chat completions endpoint."""

    def test_chat_completions_fallback(self, client, sample_chat_request):
        response = client.post("/v1/chat/completions", json=sample_chat_request)
        assert response.status_code == 200
        data = response.json()
        assert data["object"] == "chat.completion"
        assert len(data["choices"]) == 1
        assert data["choices"][0]["message"]["role"] == "assistant"

    def test_chat_completions_invalid_request(self, client):
        response = client.post("/v1/chat/completions", json={})
        assert response.status_code == 422  # validation error

    @pytest.mark.xfail(
        reason="GGUF model has vocab size mismatch (262144 vs 262145) - tensor 'token_embd.weight' shape error; cannot load in llama_cpp. Requires re-export from source.",
    )
    def test_chat_completions_real_gguf(self, client, sample_chat_request):
        sample_chat_request["messages"] = [
            {"role": "user", "content": "What is a flat band in a 2D material? Reply in one sentence."}
        ]
        sample_chat_request["max_tokens"] = 64
        response = client.post("/v1/chat/completions", json=sample_chat_request)
        assert response.status_code == 200
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        assert content.strip()
        assert not content.startswith("[fallback]")


class TestTDAPipeline:
    """Tests for the TDA pipeline endpoint."""

    def test_tda_pipeline_invalid_material(self, client, sample_tda_request):
        sample_tda_request["material_id"] = "non-existent-material"
        response = client.post("/v1/tda/pipeline", json=sample_tda_request)
        assert response.status_code == 404

    def test_tda_pipeline_invalid_request(self, client):
        response = client.post("/v1/tda/pipeline", json={})
        assert response.status_code == 422


class TestTDASearch:
    """Tests for the TDA search endpoint."""

    def test_tda_search_no_engine(self, client):
        response = client.post(
            "/v1/tda/search",
            json={"material_id": "test-001"}
        )
        # Either 503 (engine not available) or 404 (material not found)
        assert response.status_code in (404, 503)

    def test_tda_search_with_mocked_engine(self, client, monkeypatch):
        class FakeSearch:
            def classify(self, material_id):
                return {
                    "material_id": material_id,
                    "binary_flat_prob": 0.9,
                    "flatness_estimate": 0.99,
                    "space_group": "P1",
                    "sublattice": "C",
                    "model_version": "test",
                }

        import sys
        import types

        fake_module = types.ModuleType("tda_local_api")
        fake_module.TDALocalSearch = FakeSearch
        monkeypatch.setitem(sys.modules, "tda_local_api", fake_module)
        response = client.post("/v1/tda/search", json={"material_id": "2dm-1"})
        assert response.status_code == 200
        assert response.json()["material_id"] == "2dm-1"


class TestMaterialLookup:
    """Tests for the material lookup endpoint."""

    def test_get_material_not_found(self, client):
        response = client.get("/v1/materials/non-existent")
        assert response.status_code == 404

    def test_get_material_from_stable_dataset(self, client, monkeypatch):
        import app.api.v1.materials

        monkeypatch.setattr(
            app.api.v1.materials,
            "get_material_meta",
            lambda material_id: {
                "material_id": material_id,
                "space_group": "P1",
                "sublattice_element": "C",
                "flatness_score": 0.5,
                "binary_flat": True,
                "hidden_sc_candidate": 0,
                "hidden_sc_note": None,
            },
        )
        response = client.get("/v1/materials/2dm-1")
        assert response.status_code == 200
        assert response.json()["material_id"] == "2dm-1"


class TestCORS:
    """Tests for CORS configuration."""

    def test_cors_headers_present(self, client):
        response = client.options("/health")
        assert response.status_code == 200
        # CORS headers should be present
        assert "access-control-allow-origin" in response.headers
