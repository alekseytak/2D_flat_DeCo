#!/usr/bin/env python3
"""
Smoke tests for the critical fix in pipeline.py:
- compute_all=False → NEMS/KPI for only the target material
- compute_all=True → NEMS/KPI for all materials (global mode)
- Pre-computed nems_items/kpi_items → else branch
- Non-existent material_id → KeyError handling
- CLI lab run-tda → _cmd_run_tda() entry
"""

from __future__ import annotations

import sys
import os
import json
import tempfile
from unittest.mock import patch
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from unda_kem_materials_lab.pipeline import run_full_pipeline
from unda_kem_materials_lab.embeddings.material_embeddings_io import (
    MaterialEmbeddingRecord,
)
from materials_lab_cli import build_parser


TEST_MATERIAL = "2dm-3"
GEO = "simple"
N_PTS = 64
BACKEND = "placeholder"


def _make_mock_records():
    """Create a list of MaterialEmbeddingRecord for testing."""
    return [
        MaterialEmbeddingRecord(
            material_id="2dm-1",
            source_db="test",
            s_flat=0.095102,
            z_m=np.array([1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]),
            tags={},
        ),
        MaterialEmbeddingRecord(
            material_id="2dm-3",
            source_db="test",
            s_flat=0.84646,
            z_m=np.array([0.034663058753336265, 0.04018893492961772,
                           0.9910049167482665, 0.1228518491836694,
                           0.0, 0.0, 0.0, 0.0]),
            tags={},
        ),
    ]


@patch("unda_kem_materials_lab.pipeline.load_material_embeddings")
def test_single_material_default(mock_load):
    """Test 1: compute_all=False (default) — only target material."""
    print("=== TEST 1: compute_all=False (default) ===")
    mock_load.return_value = _make_mock_records()

    result = run_full_pipeline(
        material_id=TEST_MATERIAL,
        geometry_mode=GEO,
        n_points=N_PTS,
        backend=BACKEND,
        max_radius=1.0,
        max_dimension=2,
    )
    assert result["errors"] is None, f"Unexpected errors: {result['errors']}"
    assert isinstance(result["nems"], list), "nems must be a list"
    assert isinstance(result["flatness_kpi"], list), "flatness_kpi must be a list"
    assert len(result["nems"]) == 1, f"Expected 1 NEMS item, got {len(result['nems'])}"
    assert len(result["flatness_kpi"]) == 1, f"Expected 1 KPI item, got {len(result['flatness_kpi'])}"
    assert result["nems"][0]["material_id"] == TEST_MATERIAL
    assert result["flatness_kpi"][0]["structureId"] == TEST_MATERIAL
    print(f"  OK — nems count=1, kpi count=1")
    print(f"  NEMS: {result['nems'][0]['material_id']}: nems={result['nems'][0]['nems']:.4f}")
    print(f"  KPI: {result['flatness_kpi'][0]['structureId']}: score={result['flatness_kpi'][0]['flatnessScoreApprox']:.4f}")



@patch("unda_kem_materials_lab.pipeline.load_material_embeddings")
def test_global_mode(mock_load):
    """Test 2: compute_all=True — NEMS/KPI for all materials."""
    print("\n=== TEST 2: compute_all=True ===")
    mock_load.return_value = _make_mock_records()

    result = run_full_pipeline(
        material_id=TEST_MATERIAL,
        geometry_mode=GEO,
        n_points=N_PTS,
        backend=BACKEND,
        max_radius=1.0,
        max_dimension=2,
        compute_all=True,
    )
    assert result["errors"] is None, f"Unexpected errors: {result['errors']}"
    assert len(result["nems"]) > 1, f"Expected >1 NEMS items in global mode, got {len(result['nems'])}"
    assert len(result["flatness_kpi"]) > 1, f"Expected >1 KPI items in global mode, got {len(result['flatness_kpi'])}"
    print(f"  OK — nems count={len(result['nems'])}, kpi count={len(result['flatness_kpi'])} (expected >1)")



@patch("unda_kem_materials_lab.pipeline.load_material_embeddings")
def test_precomputed_items(mock_load):
    """Test 3: Pre-computed nems_items/kpi_items — else branch."""
    print("\n=== TEST 3: Pre-computed nems_items/kpi_items ===")
    mock_load.return_value = _make_mock_records()

    precomputed_nems = [
        {
            "material_id": "2dm-3",
            "S_flat": 0.85,
            "S_betti": 0.5,
            "S_T2": 0.3,
            "S_kem_decogerenc": 0.4,
            "NEMS": 0.5123,
        }
    ]
    precomputed_kpi = [
        {
            "structureId": "2dm-3",
            "flatnessScoreApprox": 0.95,
            "specVersion": "materials_lab.flatness-kpi.v0",
        }
    ]
    result = run_full_pipeline(
        material_id=TEST_MATERIAL,
        geometry_mode=GEO,
        n_points=N_PTS,
        backend=BACKEND,
        max_radius=1.0,
        max_dimension=2,
        nems_items=precomputed_nems,
        kpi_items=precomputed_kpi,
    )
    assert result["errors"] is None, f"Unexpected errors: {result['errors']}"
    assert result["nems"] == precomputed_nems, "Pre-computed NEMS items should pass through"
    assert result["flatness_kpi"] == precomputed_kpi, "Pre-computed KPI items should pass through"
    print("  OK — pre-computed items passed through correctly")



@patch("unda_kem_materials_lab.pipeline.load_material_embeddings")
def test_nonexistent_material(mock_load):
    """Test 4: Non-existent material_id → KeyError."""
    print("\n=== TEST 4: Non-existent material_id ===")
    mock_load.return_value = _make_mock_records()

    result = run_full_pipeline(
        material_id="nonexistent_material_xyz",
        geometry_mode=GEO,
        n_points=N_PTS,
        backend=BACKEND,
    )
    assert result["errors"] is not None, "Should have errors for missing material"
    assert "not found in embeddings" in result["errors"]["message"], \
        f"Unexpected error message: {result['errors']['message']}"
    print(f"  OK — properly handled: {result['errors']['message']}")



@patch("unda_kem_materials_lab.pipeline.load_material_embeddings")
def test_cli_run_tda(mock_load):
    """Test 5: CLI lab run-tda command (via _cmd_run_tda)."""
    print("\n=== TEST 5: CLI lab run-tda ===")
    mock_load.return_value = _make_mock_records()

    parser = build_parser()
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w") as f:
        out_path = f.name

    try:
        args = parser.parse_args([
            "lab", "run-tda",
            "--material-id", TEST_MATERIAL,
            "--output", out_path,
            "--max-radius", "1.0",
            "--max-dimension", "2",
            "--tda-backend", "placeholder",
            "--tda-geometry", "simple",
            "--tda-num-points", "64",
        ])
        exit_code = args.func(args)
        assert exit_code == 0, f"CLI exit code {exit_code} (expected 0)"

        with open(out_path) as f:
            data = json.load(f)
        assert "material_id" in data
        assert data["material_id"] == TEST_MATERIAL
        assert "nems" in data
        assert len(data["nems"]) == 1, f"Expected 1 NEMS item, got {len(data['nems'])}"
        assert "flatness_kpi" in data
        assert len(data["flatness_kpi"]) == 1, f"Expected 1 KPI item, got {len(data['flatness_kpi'])}"
        print(f"  OK — material_id={data['material_id']}, nems count={len(data['nems'])}, kpi count={len(data['flatness_kpi'])}")
    finally:
        if os.path.exists(out_path):
            os.unlink(out_path)


def main() -> None:
    results = {}
    tests = [
        ("single_material_default", test_single_material_default),
        ("global_mode", test_global_mode),
        ("precomputed_items", test_precomputed_items),
        ("nonexistent_material", test_nonexistent_material),
        ("cli_run_tda", test_cli_run_tda),
    ]
    failed = 0
    for name, func in tests:
        try:
            func()
            results[name] = "PASSED"
        except Exception as e:
            results[name] = f"FAILED: {e}"
            failed += 1
            import traceback
            traceback.print_exc()

    print("\n" + "=" * 50)
    print("TEST RESULTS SUMMARY")
    print("=" * 50)
    for name, status in results.items():
        print(f"  {name}: {status}")
    print(f"\n  Total: {len(tests)} | Passed: {len(tests) - failed} | Failed: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

