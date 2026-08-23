"""Integration tests for the FastAPI backend.

These tests verify that all major endpoints work together correctly
and that the FastAPI app structure is sound. Heavy external dependencies
(ripser, llama.cpp, litert-lm, TDA data engine) are mocked LOCALLY inside
each test so the suite runs fast and does not leak global state into other
test modules.
"""

from __future__ import annotations

import sys
import types

from unittest.mock import patch


def test_lab_serve_startup(client):
    """Verify the FastAPI app boots and serves its core routers (lab serve)."""
    from fastapi import FastAPI

    app = client.app
    assert isinstance(app, FastAPI)
    assert hasattr(app, "openapi")
    assert hasattr(app, "router")
    assert hasattr(app, "router")

    # Core routers are mounted and respond.
    assert client.get("/health").status_code == 200
    assert client.get("/docs").status_code == 200
    # v1 chat router mounted (200 fallback or 503 if engine unavailable)
    r = client.post(
        "/v1/chat/completions",
        json={
            "model": "m",
            "messages": [{"role": "user", "content": "hi"}],
            "stream": False,
        },
    )
    assert r.status_code in (200, 503)
    # v1 tda + materials routers mounted
    assert client.get("/v1/materials/non-existent").status_code == 404


class TestIntegrationEndpoints:
    """Integration tests for all major endpoints."""

    def test_health_endpoint_live(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        for key in (
            "status",
            "app_name",
            "app_version",
            "tda_pipeline",
            "litert_lm",
            "gguf",
        ):
            assert key in data
        assert data["status"] == "ok"
        assert data["tda_pipeline"] is True

    def test_chat_completions_fallback(self, client):
        with patch(
            "app.api.v1.chat.generate_reply",
            return_value=(
                "[fallback] This is a fallback response.",
                {
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0,
                    "source": "unavailable",
                },
            ),
        ):
            request_body = {
                "model": "test-model",
                "messages": [{"role": "user", "content": "Hello"}],
                "temperature": 0.7,
                "max_tokens": 256,
                "stream": False,
            }
            response = client.post("/v1/chat/completions", json=request_body)
            assert response.status_code == 200
            data = response.json()
            assert data["object"] == "chat.completion"
            assert "choices" in data and len(data["choices"]) >= 1

            choice = data["choices"][0]
            assert "message" in choice
            assert choice["message"]["role"] == "assistant"
            assert isinstance(choice["message"]["content"], str)

    def test_tda_pipeline_endpoint(self, client):
        with patch(
            "app.api.v1.tda.run_full_pipeline",
            return_value={
                "specVersion": "materials_lab.tda.v0",
                "material_id": "test-material-001",
                "geometry_mode": "montecarlo",
                "n_points": 256,
                "backend": "ripser_cpu",
                "tda_features": [
                    {
                        "specVersion": "materials_lab.tda.v0",
                        "backend": "ripser_cpu",
                        "max_radius": 1.0,
                        "max_dimension": 2,
                        "pointsCount": 256,
                        "betti0": 1,
                        "betti1": 1,
                        "betti2": 0,
                        "persistencePairs": [],
                        "bettiProfile": {},
                        "stableHoleFeatures": {},
                    }
                ],
                "nems": [],
                "flatness_kpi": [],
                "quantum_bundle": {},
                "errors": None,
            },
        ):
            request_body = {
                "material_id": "test-material-001",
                "geometry_mode": "montecarlo",
                "n_points": 256,
                "backend": "ripser_cpu",
                "max_radius": 1.0,
                "max_dimension": 2,
            }
            response = client.post("/v1/tda/pipeline", json=request_body)
            assert response.status_code == 200
            data = response.json()
            for key in (
                "specVersion",
                "material_id",
                "geometry_mode",
                "n_points",
                "backend",
                "tda_features",
                "nems",
                "flatness_kpi",
                "quantum_bundle",
                "errors",
            ):
                assert key in data
            assert data["material_id"] == "test-material-001"
            assert data["backend"] == "ripser_cpu"
            assert data["tda_features"][0]["betti1"] == 1

    def test_tda_search_endpoint(self, client):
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

            def classify_by_features(self, features):
                return {
                    "material_id": None,
                    "binary_flat_prob": 0.9,
                    "flatness_estimate": 0.99,
                    "space_group": "P1",
                    "sublattice": "C",
                    "model_version": "test",
                }

        fake_module = types.ModuleType("tda_local_api")
        fake_module.TDALocalSearch = FakeSearch
        # Patch only for the duration of this test (no global leak).
        with patch.dict(sys.modules, {"tda_local_api": fake_module}):
            response = client.post("/v1/tda/search", json={"material_id": "2dm-1"})
            assert response.status_code == 200
            data = response.json()
            assert data["material_id"] == "2dm-1"
            assert "binary_flat_prob" in data

    def test_materials_lookup_contract(self, client):
        def fake_meta(material_id):
            if material_id == "2dm-1":
                return {
                    "material_id": "2dm-1",
                    "space_group": "P1",
                    "sublattice_element": "C",
                    "flatness_score": 0.5,
                    "binary_flat": True,
                    "hidden_sc_candidate": 0,
                    "hidden_sc_note": None,
                }
            return None

        with patch(
            "app.api.v1.materials.get_material_meta",
            side_effect=fake_meta,
        ):
            # unknown -> 404
            r_missing = client.get("/v1/materials/unknown-material-999")
            assert r_missing.status_code == 404

            # known -> 200 with contract fields
            response = client.get("/v1/materials/2dm-1")
            assert response.status_code == 200
            data = response.json()
            assert data["material_id"] == "2dm-1"
            assert data["space_group"] == "P1"
            assert data["sublattice_element"] == "C"
            assert data["flatness_score"] == 0.5
            assert data["binary_flat"] is True
            assert data["hidden_sc_candidate"] == 0

    def test_tda_pipeline_unknown_material_404(self, client):
        with patch(
            "app.api.v1.tda.run_full_pipeline",
            side_effect=KeyError("material_id 'missing' not found in embeddings"),
        ):
            response = client.post(
                "/v1/tda/pipeline",
                json={"material_id": "missing"},
            )
            assert response.status_code == 404
            assert "not found" in response.json()["detail"].lower()

    def test_tda_pipeline_invalid_backend_422(self, client):
        # Validation happens in schema (TdaPipelineRequest) before pipeline call
        response = client.post(
            "/v1/tda/pipeline",
            json={"material_id": "test-material-001", "backend": "unknown_backend"},
        )
        assert response.status_code == 422

    def test_chat_completions_profile_routing(self, client):
        with patch(
            "app.api.v1.chat.generate_reply",
            return_value=(
                "OK",
                {
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0,
                    "source": "unavailable",
                },
            ),
        ):
            for profile in ("tda", "chrono", "ethics"):
                response = client.post(
                    "/v1/chat/completions",
                    json={
                        "model": "test",
                        "messages": [{"role": "user", "content": "hi"}],
                        "profile": profile,
                    },
                )
                assert response.status_code == 200
                assert response.json()["model_profile"] == profile

    def test_chat_completions_invalid_profile_422(self, client):
        response = client.post(
            "/v1/chat/completions",
            json={
                "model": "test",
                "messages": [{"role": "user", "content": "hi"}],
                "profile": "invalid",
            },
        )
        assert response.status_code == 422
        detail = response.json()["detail"]
        assert detail["error"] == "invalid_profile"
        assert set(detail["valid_profiles"]) == {"tda", "chrono", "ethics"}

    def test_usage_field_in_chat_response(self, client):
        with patch(
            "app.api.v1.chat.generate_reply",
            return_value=(
                "OK",
                {
                    "prompt_tokens": 10,
                    "completion_tokens": 20,
                    "total_tokens": 30,
                    "source": "provider",
                },
            ),
        ):
            response = client.post(
                "/v1/chat/completions",
                json={
                    "model": "test",
                    "messages": [{"role": "user", "content": "hi"}],
                },
            )
            assert response.status_code == 200
            data = response.json()
            usage = data["usage"]
            assert usage["prompt_tokens"] == 10
            assert usage["completion_tokens"] == 20
            assert usage["total_tokens"] == 30
            assert usage["source"] == "provider"
