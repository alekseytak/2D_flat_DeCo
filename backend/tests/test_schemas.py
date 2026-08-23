from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from app.schemas import (
    TdaPipelineRequest,
    TdaPipelineResponse,
    HealthResponse,
    TdaFeatureItem,
    NemsScoreItem,
    FlatnessKpiItem,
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

    def test_invalid_backend_rejected(self):
        with pytest.raises(ValidationError):
            TdaPipelineRequest(material_id="test", backend="unknown")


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

    def test_tda_features_is_list_of_models(self):
        """tda_features is always a list of TdaFeatureItem at runtime."""
        feat = TdaFeatureItem(
            specVersion="v0",
            backend="ripser_cpu",
            max_radius=1.0,
            max_dimension=2,
            pointsCount=10,
            betti0=1,
            betti1=0,
            betti2=0,
            persistencePairs=[],
            bettiProfile={},
            stableHoleFeatures={},
        )
        resp = TdaPipelineResponse(
            specVersion="materials_lab.tda.v0",
            material_id="test-001",
            geometry_mode="montecarlo",
            n_points=256,
            backend="ripser_cpu",
            tda_features=[feat],
            nems=[
                NemsScoreItem(
                    material_id="test-001",
                    source_db="db",
                    s_flat=0.8,
                    s_betti=0.5,
                    s_t2=0.3,
                    s_kem_decogerenc=0.2,
                    nems=0.6,
                )
            ],
            flatness_kpi=[
                FlatnessKpiItem(
                    structureId="test-001",
                    kagomeFlag=False,
                    flatnessScoreApprox=0.8,
                    specVersion="v0",
                    notes="stub",
                )
            ],
            quantum_bundle={"bundleId": "bundle_1_1_1"},
            errors=None,
        )
        assert isinstance(resp.tda_features, list)
        assert isinstance(resp.tda_features[0], TdaFeatureItem)
        assert resp.tda_features[0].backend == "ripser_cpu"

    def test_tda_features_rejects_single_dict(self):
        """A bare dict is no longer accepted: runtime always wraps in a list."""
        with pytest.raises(ValidationError):
            TdaPipelineResponse(
                specVersion="materials_lab.tda.v0",
                material_id="test-001",
                geometry_mode="montecarlo",
                n_points=256,
                backend="ripser_cpu",
                tda_features={"betti": [0, 1, 0]},
                nems=None,
                flatness_kpi=None,
                quantum_bundle=None,
                errors=None,
            )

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
            errors={"message": "pipeline failed", "traceback": "..."},
        )
        assert resp.tda_features is None
        assert isinstance(resp.errors, dict)

    def test_nems_is_list_of_models(self):
        """nems must be a list of NemsScoreItem (never a single dict)."""
        resp = TdaPipelineResponse(
            specVersion="materials_lab.tda.v0",
            material_id="test-001",
            geometry_mode="montecarlo",
            n_points=256,
            backend="ripser_cpu",
            tda_features=None,
            nems=[
                NemsScoreItem(
                    material_id="test-001",
                    source_db="db",
                    s_flat=0.8,
                    s_betti=0.5,
                    s_t2=0.3,
                    s_kem_decogerenc=0.2,
                    nems=0.5,
                )
            ],
            flatness_kpi=None,
            quantum_bundle=None,
            errors=None,
        )
        assert isinstance(resp.nems, list)
        assert isinstance(resp.nems[0], NemsScoreItem)
        assert resp.nems[0].material_id == "test-001"

    def test_flatness_kpi_is_list_of_models(self):
        """flatness_kpi must be a list of FlatnessKpiItem (never a single dict)."""
        resp = TdaPipelineResponse(
            specVersion="materials_lab.tda.v0",
            material_id="test-001",
            geometry_mode="montecarlo",
            n_points=256,
            backend="ripser_cpu",
            tda_features=None,
            nems=None,
            flatness_kpi=[
                FlatnessKpiItem(
                    structureId="test-001",
                    kagomeFlag=False,
                    flatnessScoreApprox=0.8,
                    specVersion="v0",
                    notes="stub",
                )
            ],
            quantum_bundle=None,
            errors=None,
        )
        assert isinstance(resp.flatness_kpi, list)
        assert isinstance(resp.flatness_kpi[0], FlatnessKpiItem)
        assert resp.flatness_kpi[0].structureId == "test-001"


class TestTdaPipelineResponseContract:
    """Validate a realistic run_full_pipeline result and JSON shape."""

    @staticmethod
    def _fixture_result() -> dict:
        return {
            "specVersion": "materials_lab.tda.v0",
            "material_id": "2dm-3",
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
                    "betti0": 12,
                    "betti1": 3,
                    "betti2": 0,
                    "persistencePairs": [],
                    "bettiProfile": {},
                    "stableHoleFeatures": {},
                    "material_id": "2dm-3",
                }
            ],
            "nems": [
                {
                    "material_id": "2dm-3",
                    "source_db": "2dmatpedia",
                    "s_flat": 0.84646,
                    "s_betti": 0.5,
                    "s_t2": 0.4,
                    "s_kem_decogerenc": 0.3,
                    "nems": 0.62,
                }
            ],
            "flatness_kpi": [
                {
                    "specVersion": "materials_lab.flatness-kpi.v0",
                    "structureId": "2dm-3",
                    "kagomeFlag": False,
                    "flatnessScoreApprox": 0.71,
                    "notes": "hash-based stub",
                }
            ],
            "quantum_bundle": {"bundleId": "bundle_1_1_1", "specVersion": "..."},
            "errors": None,
        }

    def test_fixture_validates(self):
        resp = TdaPipelineResponse(**self._fixture_result())
        assert resp.material_id == "2dm-3"
        assert isinstance(resp.nems, list)
        assert isinstance(resp.flatness_kpi, list)
        assert isinstance(resp.nems[0], NemsScoreItem)
        assert isinstance(resp.flatness_kpi[0], FlatnessKpiItem)

    def test_fixture_serializes_as_arrays(self):
        resp = TdaPipelineResponse(**self._fixture_result())
        payload = json.loads(resp.model_dump_json())
        assert isinstance(payload["nems"], list)
        assert isinstance(payload["flatness_kpi"], list)
        assert isinstance(payload["tda_features"], list)
        # element shapes preserved
        assert payload["nems"][0]["material_id"] == "2dm-3"
        assert "flatnessScoreApprox" in payload["flatness_kpi"][0]
        assert payload["tda_features"][0]["backend"] == "ripser_cpu"

    def test_errors_shape(self):
        """errors carries {message, traceback} on failure."""
        resp = TdaPipelineResponse(
            specVersion="materials_lab.tda.v0",
            material_id="missing",
            geometry_mode="montecarlo",
            n_points=256,
            backend="ripser_cpu",
            tda_features=None,
            nems=None,
            flatness_kpi=None,
            quantum_bundle=None,
            errors={"message": "material_id 'missing' not found", "traceback": "..."},
        )
        assert resp.errors["message"]
        assert "traceback" in resp.errors
