from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas import (
    TdaPipelineRequest,
    TdaPipelineResponse,
    TdaSearchRequest,
    TdaSearchResponse,
    MaterialMetaResponse,
    HealthResponse,
)
class TestTdaPipelineRequest:
    def test_valid_request(self):
        req = TdaPipelineRequest(material_id="test-001")
        assert req.material_id == "test-001"
        assert req.geometry_mode == "montecarlo"
        assert req.n_points == 256
        assert req.backend == "ripser_cpu"

    def test_custom_values(self):
        req = TdaPipelineRequest(
            material_id="test-002",
            geometry_mode="simple",
            n_points=128,
            backend="placeholder",
        )
        assert req.geometry_mode == "simple"
        assert req.n_points == 128
        assert req.backend == "placeholder"

    def test_missing_material_id(self):
        with pytest.raises(ValidationError):
            TdaPipelineRequest()
class TestHealthResponse:
    def test_valid_response(self):
        resp = HealthResponse(
            status="ok",
            app_name="Test API",
            app_version="1.0.0",
            tda_pipeline=True,
            litert_lm=False,
        )
        assert resp.status == "ok"
        assert resp.app_name == "Test API"
        assert resp.app_version == "1.0.0"
        assert resp.tda_pipeline is True
        assert resp.litert_lm is False

    def test_with_app_info(self):
        resp = HealthResponse(
            status="ok",
            app_name="Test API",
            app_version="1.0.0",
            tda_pipeline=True,
            litert_lm=True,
        )
        assert resp.app_name == "Test API"
        assert resp.app_version == "1.0.0"


class TestTdaPipelineResponseTypes:
    """Verify TdaPipelineResponse field types match run_full_pipeline output."""

    def test_tda_features_accepts_dict(self):
        """tda_features should accept a single dict (single-material mode)."""
        resp = TdaPipelineResponse(
            specVersion="materials_lab.tda.v0",
            material_id="test-001",
            geometry_mode="montecarlo",
            n_points=256,
            backend="ripser_cpu",
            tda_features={"betti": [0, 1, 0], "n_points": 10},
            nems=[{"material_id": "test-001", "score": 0.5}],
            flatness_kpi=[{"material_id": "test-001", "flatness": 0.8}],
            quantum_bundle={"bundle": "data"},
            errors=None,
        )
        assert isinstance(resp.tda_features, dict)
        assert resp.tda_features["betti"] == [0, 1, 0]

    def test_tda_features_accepts_list(self):
        """tda_features should accept a list of dicts (compute_all mode)."""
        resp = TdaPipelineResponse(
            specVersion="materials_lab.tda.v0",
            material_id="test-001",
            geometry_mode="montecarlo",
            n_points=256,
            backend="ripser_cpu",
            tda_features=[
                {"betti": [0, 1, 0], "n_points": 10},
                {"betti": [1, 0, 0], "n_points": 20},
            ],
            nems=[{"material_id": "test-001", "score": 0.5}],
            flatness_kpi=[{"material_id": "test-001", "flatness": 0.8}],
            quantum_bundle={"bundle": "data"},
            errors=None,
        )
        assert isinstance(resp.tda_features, list)
        assert len(resp.tda_features) == 2

    def test_tda_features_none(self):
        """tda_features should accept None (error case)."""
        resp = TdaPipelineResponse(
            specVersion="materials_lab.tda.v0",
            material_id="test-001",
            geometry_mode="montecarlo",
            n_points=256,
            backend="ripser_cpu",
            tda_features=None,
            nems=None,
            flatness_kpi=None,
            quantum_bundle=None,
            errors={"message": "pipeline failed"},
        )
        assert resp.tda_features is None
        assert isinstance(resp.errors, dict)

    def test_nems_is_list(self):
        """nems must be a list of dicts, not a single dict."""
        resp = TdaPipelineResponse(
            specVersion="materials_lab.tda.v0",
            material_id="test-001",
            geometry_mode="montecarlo",
            n_points=256,
            backend="ripser_cpu",
            tda_features=None,
            nems=[{"material_id": "test-001", "score": 0.5}],
            flatness_kpi=None,
            quantum_bundle=None,
            errors=None,
        )
        assert isinstance(resp.nems, list)
        assert isinstance(resp.nems[0], dict)

    def test_flatness_kpi_is_list(self):
        """flatness_kpi must be a list of dicts, not a single dict."""
        resp = TdaPipelineResponse(
            specVersion="materials_lab.tda.v0",
            material_id="test-001",
            geometry_mode="montecarlo",
            n_points=256,
            backend="ripser_cpu",
            tda_features=None,
            nems=None,
            flatness_kpi=[{"material_id": "test-001", "flatness": 0.8}],
            quantum_bundle=None,
            errors=None,
        )
        assert isinstance(resp.flatness_kpi, list)
        assert isinstance(resp.flatness_kpi[0], dict)
