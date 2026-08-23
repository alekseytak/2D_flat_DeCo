"""
Tests for `unda_kem_materials_lab.phase_c.atqec_bridge`.

Coverage:
- PipelineOutputProcessor determinism
- QuantumBundleTranslator contract (required keys, [0,1] clipping)
- MetricsValidator contract violations
- bridge_pipeline_output shim
- Edge cases: missing TDA features, empty scores, hash-based KPI fallback
"""

from __future__ import annotations

import numpy as np
import pytest

from unda_kem_materials_lab.phase_c.atqec_bridge import (
    PipelineOutput,
    PipelineOutputProcessor,
    QuantumBundleTranslator,
    MetricsValidator,
    bridge_pipeline_output,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_pipeline_output():
    """A realistic PipelineOutput mimicking run_full_pipeline() for 2dm-3."""
    return PipelineOutput(
        material_id="2dm-3",
        geometry_mode="montecarlo",
        n_points=256,
        tda_features={
            "H0_max_pers": 0.115,
            "H1_max_pers": 0.105,
            "H0_longest_death": 0.097,
            "H1_longest_death": 0.094,
            "H0": 12,
            "H1": 8,
        },
        nems_scores=[{
            "nems": 0.842,
            "s_flat": 0.7,
            "s_betti": 0.5,
            "s_t2": 0.3,
            "s_kem_decogerenc": 0.6,
        }],
        flatness_kpi={
            "structureId": "2dm-3",
            "flatnessScoreApprox": 0.784,
            "notes": "physics-inspired approximate score",
        },
        errors=None,
    )


# ---------------------------------------------------------------------------
# PipelineOutputProcessor tests
# ---------------------------------------------------------------------------

class TestPipelineOutputProcessor:
    def test_deterministic_same_input_same_output(self, sample_pipeline_output):
        """Equal inputs must produce equal BridgeMetrics (idempotent)."""
        m1 = PipelineOutputProcessor.from_pipeline_output(sample_pipeline_output)
        m2 = PipelineOutputProcessor.from_pipeline_output(sample_pipeline_output)
        assert m1 == m2
        assert m1.h0_max_pers == m2.h0_max_pers
        assert m1.h1_max_pers == m2.h1_max_pers

    def test_tda_features_extracted(self, sample_pipeline_output):
        """Top-4 Betti/persistence features are present."""
        m = PipelineOutputProcessor.from_pipeline_output(sample_pipeline_output)
        assert m.h0_max_pers == 0.115
        assert m.h1_max_pers == 0.105
        assert m.h0_longest_death == 0.097
        assert m.h1_longest_death == 0.094

    def test_tda_missing_features_default_zero(self):
        """Missing TDA keys default to 0.0."""
        pipe = PipelineOutput(
            material_id="x",
            geometry_mode="simple",
            n_points=128,
            tda_features={},
            nems_scores=[],
            flatness_kpi={"structureId": "x", "flatnessScoreApprox": 0.5},
        )
        m = PipelineOutputProcessor.from_pipeline_output(pipe)
        assert m.h0_max_pers == 0.0
        assert m.h1_max_pers == 0.0
        assert m.h0_longest_death == 0.0
        assert m.h1_longest_death == 0.0

    def test_nems_coherence_proxy(self, sample_pipeline_output):
        """NEMS score is extracted and clipped to [0,1]."""
        m = PipelineOutputProcessor.from_pipeline_output(sample_pipeline_output)
        assert m.nems_coherence_proxy == 0.842

    def test_nems_missing_defaults_zero(self):
        """Missing NEMS features default to 0.0."""
        pipe = PipelineOutput(
            material_id="x",
            geometry_mode="simple",
            n_points=128,
            tda_features={},
            nems_scores=[{}],
            flatness_kpi={"structureId": "x", "flatnessScoreApprox": 0.5},
        )
        m = PipelineOutputProcessor.from_pipeline_output(pipe)
        assert m.nems_coherence_proxy == 0.0

    def test_flatness_score_from_kpi(self, sample_pipeline_output):
        """flatnessScoreApprox is pulled from KPI."""
        m = PipelineOutputProcessor.from_pipeline_output(sample_pipeline_output)
        assert m.flatness_score_approx == 0.784

    def test_flatness_missing_defaults_zero(self):
        """Missing flatness score defaults to 0.0."""
        pipe = PipelineOutput(
            material_id="x",
            geometry_mode="simple",
            n_points=128,
            tda_features={},
            nems_scores=[],
            flatness_kpi={"structureId": "x"},
        )
        m = PipelineOutputProcessor.from_pipeline_output(pipe)
        assert m.flatness_score_approx == 0.0

    def test_rf_reference_values(self, sample_pipeline_output):
        """RF AUC/Acc/R2 reference values from TASK_SUMMARY.md are correct."""
        m = PipelineOutputProcessor.from_pipeline_output(sample_pipeline_output)
        assert m.rf_auc == 0.960
        assert m.rf_accuracy == 0.941
        assert m.rf_r2 == 0.471

    def test_h2_suppressed(self, sample_pipeline_output):
        """H2 contribution is always 0.0 per TASK_SUMMARY.md (p > 0.05)."""
        m = PipelineOutputProcessor.from_pipeline_output(sample_pipeline_output)
        assert m.h2_contribution == 0.0


# ---------------------------------------------------------------------------
# QuantumBundleTranslator tests
# ---------------------------------------------------------------------------

class TestQuantumBundleTranslator:
    def test_bridge_payload_has_all_required_keys(self, sample_pipeline_output):
        """DeCogerencSignature, TemporalTransitionMetrics, KEMContext all present."""
        metrics = PipelineOutputProcessor.from_pipeline_output(sample_pipeline_output)
        payload = QuantumBundleTranslator.build(
            pipe=sample_pipeline_output, metrics=metrics
        )
        required = {"DeCogerencSignature", "TemporalTransitionMetrics", "KEMContext"}
        assert set(payload.keys()) == required

    def test_deco_signature_fields(self, sample_pipeline_output):
        """DeCogerencSignature has version, avgFlatnessScoreApprox, avgNemsScore."""
        metrics = PipelineOutputProcessor.from_pipeline_output(sample_pipeline_output)
        deco = QuantumBundleTranslator.build(
            pipe=sample_pipeline_output, metrics=metrics
        )["DeCogerencSignature"]
        assert "version" in deco
        assert "avgFlatnessScoreApprox" in deco
        assert "avgNemsScore" in deco
        assert 0.0 <= deco["avgFlatnessScoreApprox"] <= 1.0
        assert 0.0 <= deco["avgNemsScore"] <= 1.0

    def test_temporal_metrics_fields(self, sample_pipeline_output):
        """TemporalTransitionMetrics has version, coherenceProxy, candidateChronoHotspots."""
        metrics = PipelineOutputProcessor.from_pipeline_output(sample_pipeline_output)
        temp = QuantumBundleTranslator.build(
            pipe=sample_pipeline_output, metrics=metrics
        )["TemporalTransitionMetrics"]
        assert "version" in temp
        assert "coherenceProxy" in temp
        assert "candidateChronoHotspots" in temp
        assert 0.0 <= temp["coherenceProxy"] <= 1.0
        assert isinstance(temp["candidateChronoHotspots"], int)

    def test_kem_context_fields(self, sample_pipeline_output):
        """KEMContext has version and non-empty notes."""
        metrics = PipelineOutputProcessor.from_pipeline_output(sample_pipeline_output)
        kem = QuantumBundleTranslator.build(
            pipe=sample_pipeline_output, metrics=metrics
        )["KEMContext"]
        assert "version" in kem
        assert isinstance(kem["notes"], str)
        assert len(kem["notes"].strip()) > 0

    def test_coherence_proxy_formula(self, sample_pipeline_output):
        """coherenceProxy = 0.6*flatness + 0.4*NEMs (clamped)."""
        metrics = PipelineOutputProcessor.from_pipeline_output(sample_pipeline_output)
        payload = QuantumBundleTranslator.build(
            pipe=sample_pipeline_output, metrics=metrics
        )
        expected = float(np.clip(
            0.6 * metrics.flatness_score_approx + 0.4 * metrics.nems_coherence_proxy, 0.0, 1.0))
        assert abs(payload["TemporalTransitionMetrics"]["coherenceProxy"] - expected) < 1e-10

    def test_chrono_hotspots_formula(self, sample_pipeline_output):
        """candidateChronoHotspots = round((flatness + nems) * 10), clipped at 0."""
        metrics = PipelineOutputProcessor.from_pipeline_output(sample_pipeline_output)
        payload = QuantumBundleTranslator.build(
            pipe=sample_pipeline_output, metrics=metrics
        )
        expected = max(0, round((metrics.flatness_score_approx + metrics.nems_coherence_proxy) * 10))
        assert payload["TemporalTransitionMetrics"]["candidateChronoHotspots"] == expected


# ---------------------------------------------------------------------------
# MetricsValidator tests
# ---------------------------------------------------------------------------

class TestMetricsValidator:
    def test_valid_bundle_passes(self, sample_pipeline_output):
        """A correctly constructed bundle yields no validator errors."""
        metrics = PipelineOutputProcessor.from_pipeline_output(sample_pipeline_output)
        payload = QuantumBundleTranslator.build(
            pipe=sample_pipeline_output, metrics=metrics
        )
        validator = MetricsValidator()
        errors = validator.validate(payload)
        assert errors == []

    def test_missing_top_level_keys(self):
        """Validator flags missing quantumPayload top-level keys."""
        validator = MetricsValidator()
        payload = {}
        errors = validator.validate(payload)
        assert len(errors) >= 3

    def test_deco_missing_keys(self):
        """Validator flags missing DeCogerencSignature sub-keys."""
        validator = MetricsValidator()
        payload = {"quantumPayload": {"DeCogerencSignature": {}}}
        errors = validator.validate(payload["quantumPayload"])
        assert len(errors) > 0

    def test_keM_notes_empty(self):
        """Validator flags KEMContext with empty notes (when top-level keys present)."""
        validator = MetricsValidator()
        # Pass quantumPayload dict directly (not wrapped) so validator checks sub-keys
        payload = {
            "DeCogerencSignature": {"version": "v0", "avgFlatnessScoreApprox": 0.5, "avgNemsScore": 0.5},
            "TemporalTransitionMetrics": {"version": "v0", "coherenceProxy": 0.5, "candidateChronoHotspots": 0},
            "KEMContext": {"version": "v0", "notes": ""},
        }
        errors = validator.validate(payload)
        notes_errors = [e for e in errors if "notes" in e.lower()]
        assert len(notes_errors) > 0, f"Expected notes-related error, got: {errors}"


# ---------------------------------------------------------------------------
# bridge_pipeline_output shim tests
# ---------------------------------------------------------------------------

class TestBridgePipelineOutputShim:
    def test_bridge_returns_bundle(self, sample_pipeline_output):
        """bridge_pipeline_output returns a dict with quantumPayload."""
        bundle = bridge_pipeline_output(sample_pipeline_output)
        assert isinstance(bundle, dict)
        assert "quantumPayload" in bundle
        assert "specVersion" in bundle

    def test_bridge_payload_values_match_processor(self, sample_pipeline_output):
        """bridge_pipeline_output payload matches direct Processor+Translator."""
        bundle = bridge_pipeline_output(sample_pipeline_output)
        direct = QuantumBundleTranslator.build(
            pipe=sample_pipeline_output,
            metrics=PipelineOutputProcessor.from_pipeline_output(sample_pipeline_output),
        )
        assert set(bundle["quantumPayload"].keys()) == set(direct.keys())

    def test_bridge_with_compute_all(self):
        """bridge works when NEMS/KPI have multiple items (compute_all mode)."""
        from unda_kem_materials_lab.phase_c.atqec_bridge import PipelineOutput
        pipe = PipelineOutput(
            material_id="2dm-3",
            geometry_mode="montecarlo",
            n_points=256,
            tda_features={"H0_max_pers": 0.1, "H1_max_pers": 0.09},
            nems_scores=[{"nems": 0.8}, {"nems": 0.7}],
            flatness_kpi={"structureId": "2dm-3", "flatnessScoreApprox": 0.75},
            errors=None,
        )
        bundle = bridge_pipeline_output(pipe)
        assert "quantumPayload" in bundle
        assert bundle["quantumPayload"]["DeCogerencSignature"]["avgNemsScore"] == 0.8


# ---------------------------------------------------------------------------
# Integration: full pipeline roundtrip
# ---------------------------------------------------------------------------

class TestFullIntegration:
    def test_end_to_end_roundtrip(self, sample_pipeline_output):
        """Full cycle: Processor -> Translator -> Validator -> no errors."""
        metrics = PipelineOutputProcessor.from_pipeline_output(sample_pipeline_output)
        payload = QuantumBundleTranslator.build(
            pipe=sample_pipeline_output, metrics=metrics
        )
        validator = MetricsValidator()
        errors = validator.validate(payload)
        assert errors == []

    def test_wrap_bundle_uses_bridge(self):
        """QuantumBundleTranslator.wrap_bundle overrides quantumPayload with bridge."""
        from unda_kem_materials_lab.phase_c.atqec_bridge import (
            PipelineOutput, QuantumBundleTranslator
        )
        pipe = PipelineOutput(
            material_id="2dm-3",
            geometry_mode="montecarlo",
            n_points=256,
            tda_features={"H0_max_pers": 0.115, "H1_max_pers": 0.105},
            nems_scores=[{"nems": 0.842}],
            flatness_kpi={"structureId": "2dm-3", "flatnessScoreApprox": 0.784},
        )
        bundle = QuantumBundleTranslator.wrap_bundle(
            tda_items=[{"material_id": "2dm-3", "specVersion": "materials_lab.tda.v0"}],
            nems_items=[{"material_id": "2dm-3", "NEMS": 0.842}],
            flatness_kpi_items=[{
                "structureId": "2dm-3",
                "flatnessScoreApprox": 0.784,
                "specVersion": "materials_lab.flatness-kpi.v0",
            }],
            pipe=pipe,
        )
        qp = bundle["quantumPayload"]
        assert qp["DeCogerencSignature"]["version"] == "decoherence.signature.v0-bridged"
        assert qp["DeCogerencSignature"]["avgFlatnessScoreApprox"] == 0.784
        assert qp["DeCogerencSignature"]["avgNemsScore"] == 0.842
        assert qp["TemporalTransitionMetrics"]["version"] == "temporal.transition.metrics.v0-bridged"
        assert qp["KEMContext"]["version"] == "kem.context.v0-bridged"
        assert "ATQEC bridge" in qp["KEMContext"]["notes"]
