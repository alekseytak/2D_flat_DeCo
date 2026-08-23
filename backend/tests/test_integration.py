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

import pytest
from unittest.mock import patch
from pydantic import ValidationError

from app.schemas import (
    TdaPipelineRequest,
    TdaSearchRequest,
    MaterialMetaResponse,
    HealthResponse,
)


def test_lab_serve_startup(client):
    """Verify the FastAPI app boots and serves its core routers (lab serve)."""
    from fastapi import FastAPI

    app = client.app
    assert isinstance(app, FastAPI)
    assert hasattr(app, "openapi")
    assert hasattr(app, "router")

    # Core routers are mounted and respond.
    assert client.get("/health").status_code == 200
    assert client.get("/docs").status_code == 200
    # v1 chat router mounted (200 fallback or 503 if engine unavailable)
    r = client.post(
        "/v1/chat/completions",
        json={"model": "m", "messages": [{"role": "user", "content": "hi"}], "stream": False},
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
        for key in ("status", "app_name", "app_version", "tda_pipeline",
                    "litert_lm", "gguf"):
            assert key in data
        assert data["status"] == "ok"
        assert data["tda_pipeline"] is True

    def test_chat_completions_fallback(self, client):
        with patch(
            "app.engine.generate_reply",
            return_value=("[fallback] This is a fallback response.",
                         {"prompt_tokens": 0, "completion_tokens": 0,
                          "total_tokens": 0, "source": "unavailable"}),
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
                "tda_features": [{"betti": [0, 1, 0]}],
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
            for key in ("specVersion", "material_id", "geometry_mode",
                        "n_points", "backend", "tda_features", "nems",
                        "flatness_kpi", "quantum_bundle", "errors"):
                assert key in data
            assert data["material_id"] == "test-material-001"
            assert data["backend"] == "ripser_cpu"
            assert data["tda_features"][0]["betti"] == [0, 1, 0]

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
            response = client.post(
                "/v1/tda/search", json={"material_id": "2dm-1"}
            )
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
            for key in ("material_id", "space_group", "sublattice_element",
                        "flatness_score", "binary_flat", "hidden_sc_candidate",
                        "hidden_sc_note"):
                assert key in data
            assert data["material_id"] == "2dm-1"
            assert data["space_group"] == "P1"
            assert data["sublattice_element"] == "C"
            assert data["flatness_score"] == 0.5
            assert data["binary_flat"] is True

    def test_cors_preflight(self, client):
        response = client.options("/health")
        assert response.status_code == 200
        headers = response.headers
        assert "access-control-allow-origin" in headers
        assert "access-control-allow-methods" in headers
        assert "access-control-allow-headers" in headers


class TestPydanticSchemas:
    """Tests for Pydantic schema validation of all request/response models."""

    def test_tda_pipeline_request_valid_modes(self):
        for mode in ["montecarlo", "simple", "auto"]:
            request = TdaPipelineRequest(
                material_id="test-001",
                geometry_mode=mode,
                n_points=256,
                backend="ripser_cpu",
            )
            assert request.geometry_mode == mode

    def test_tda_pipeline_request_requires_material_id(self):
        # material_id is mandatory -> omitting it must raise ValidationError
        with pytest.raises(ValidationError):
            TdaPipelineRequest(
                geometry_mode="montecarlo",
                n_points=256,
                backend="ripser_cpu",
            )

    def test_tda_pipeline_request_defaults(self):
        request = TdaPipelineRequest(material_id="test-001")
        assert request.geometry_mode == "montecarlo"
        assert request.n_points == 256
        assert request.backend == "ripser_cpu"

    def test_tda_search_request_validates_fields(self):
        request = TdaSearchRequest(material_id="test-001")
        assert request.material_id == "test-001"
        assert request.features is None

        request = TdaSearchRequest(features={"flatness": 0.8})
        assert request.material_id is None
        assert request.features == {"flatness": 0.8}

    def test_material_meta_response_shape(self):
        meta = MaterialMetaResponse(
            material_id="mat-001",
            space_group="P1",
            sublattice_element="Si",
            flatness_score=0.75,
            binary_flat=False,
            hidden_sc_candidate=1,
            hidden_sc_note="Test note",
        )
        assert meta.material_id == "mat-001"
        assert meta.space_group == "P1"
        assert meta.flatness_score == 0.75
        assert meta.binary_flat is False

        meta_min = MaterialMetaResponse(material_id="mat-002")
        assert meta_min.space_group is None
        assert meta_min.sublattice_element is None

    def test_health_response_shape(self):
        health = HealthResponse(
            status="ok",
            app_name="Test API",
            app_version="1.0.0",
            tda_pipeline=True,
            litert_lm=False,
            gguf=True,
        )
        assert health.status == "ok"
        assert health.tda_pipeline is True
        assert health.litert_lm is False
