"""
Tests for `unda_kem_materials_lab/nems/scores.py` normalization stability.

Covers:
- Same S_flat → same scores regardless of batch additions
- None/NaN S_flat → deterministic fallback (not crash)
- Boundary values (0, 1)
- Reproducible expected score on control example
"""

from __future__ import annotations

import math


from unda_kem_materials_lab.nems.scores import compute_nems_for_all_materials


# ---------------------------------------------------------------------------
# Stability: adding extreme material does NOT change existing scores
# ---------------------------------------------------------------------------

class TestNormalizationStability:
    def test_same_scores_regardless_of_batch(self):
        """Same S_flat → same scores even when extreme material added."""
        base = [
            {"material_id": "a", "source_db": "db", "S_flat": 0.5},
            {"material_id": "b", "source_db": "db", "S_flat": 0.7},
            {"material_id": "c", "source_db": "db", "S_flat": 0.9},
        ]
        extreme = base + [
            {"material_id": "extreme", "source_db": "db", "S_flat": 0.99999}
        ]

        base_scores = compute_nems_for_all_materials(base)
        extreme_scores = compute_nems_for_all_materials(extreme)

        for i in range(3):
            assert abs(base_scores[i].nems - extreme_scores[i].nems) < 1e-10, (
                f"Score for {base_scores[i].material_id} changed: "
                f"{base_scores[i].nems} != {extreme_scores[i].nems}"
            )

    def test_boundary_zero(self):
        """S_flat=0 → nems in [0,1], not negative."""
        scores = compute_nems_for_all_materials([
            {"material_id": "zero", "source_db": "db", "S_flat": 0.0},
        ])
        assert 0.0 <= scores[0].nems <= 1.0

    def test_boundary_one(self):
        """S_flat=1 → nems in [0,1], not >1."""
        scores = compute_nems_for_all_materials([
            {"material_id": "one", "source_db": "db", "S_flat": 1.0},
        ])
        assert 0.0 <= scores[0].nems <= 1.0


# ---------------------------------------------------------------------------
# None/NaN handling (P1 fix)
# ---------------------------------------------------------------------------

class TestNoneNanHandling:
    def test_none_s_flat_does_not_crash(self):
        """None S_flat → deterministic fallback, not TypeError."""
        scores = compute_nems_for_all_materials([
            {"material_id": "none", "source_db": "db", "S_flat": None},
        ])
        assert 0.0 <= scores[0].nems <= 1.0
        assert math.isfinite(scores[0].nems)

    def test_nan_s_flat_does_not_propagate(self):
        """NaN S_flat → deterministic fallback, not NaN scores."""
        scores = compute_nems_for_all_materials([
            {"material_id": "nan", "source_db": "db", "S_flat": float("nan")},
        ])
        assert 0.0 <= scores[0].nems <= 1.0
        assert math.isfinite(scores[0].nems), (
            f"NaN S_flat propagated: nems={scores[0].nems}"
        )

    def test_inf_s_flat_does_not_propagate(self):
        """Inf S_flat → deterministic fallback, not inf scores."""
        scores = compute_nems_for_all_materials([
            {"material_id": "inf", "source_db": "db", "S_flat": float("inf")},
        ])
        assert 0.0 <= scores[0].nems <= 1.0
        assert math.isfinite(scores[0].nems), (
            f"Inf S_flat propagated: nems={scores[0].nems}"
        )

    def test_missing_s_flat_key(self):
        """Missing S_flat key → deterministic fallback."""
        scores = compute_nems_for_all_materials([
            {"material_id": "missing", "source_db": "db"},  # no S_flat key
        ])
        assert 0.0 <= scores[0].nems <= 1.0
        assert math.isfinite(scores[0].nems)

    def test_string_s_flat(self):
        """String S_flat → coerced to float if possible."""
        scores = compute_nems_for_all_materials([
            {"material_id": "str", "source_db": "db", "S_flat": "0.5"},
        ])
        assert 0.0 <= scores[0].nems <= 1.0
        assert math.isfinite(scores[0].nems)

    def test_garbage_s_flat(self):
        """Unparseable string → deterministic fallback."""
        scores = compute_nems_for_all_materials([
            {"material_id": "garbage", "source_db": "db", "S_flat": "not_a_number"},
        ])
        assert 0.0 <= scores[0].nems <= 1.0
        assert math.isfinite(scores[0].nems)


# ---------------------------------------------------------------------------
# Reproducibility
# ---------------------------------------------------------------------------

class TestReproducibility:
    def test_control_example_reproducible(self):
        """Same input → same score every time (deterministic)."""
        materials = [
            {"material_id": "ctrl", "source_db": "db", "S_flat": 0.7},
        ]
        s1 = compute_nems_for_all_materials(materials)[0].nems
        s2 = compute_nems_for_all_materials(materials)[0].nems
        assert s1 == s2
        assert math.isfinite(s1)

    def test_all_scores_in_range(self):
        """All NEMS scores must be in [0,1]."""
        materials = [
            {"material_id": f"m{i}", "source_db": "db", "S_flat": v}
            for i, v in enumerate([0.0, 0.25, 0.5, 0.75, 1.0, None, float("nan")])
        ]
        scores = compute_nems_for_all_materials(materials)
        for s in scores:
            assert 0.0 <= s.nems <= 1.0, f"Score out of range: {s.nems}"
            assert math.isfinite(s.nems), f"Non-finite score: {s.nems}"
