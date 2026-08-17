from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable


def run_cmd(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True)


def _assert_tda_ok(path: Path, *, expected_points_count: int) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    # CLI outputs a single JSON object (not a list)
    if not isinstance(payload, dict):
        raise AssertionError(f"Expected run-tda output to be a JSON object, got {type(payload).__name__}.")

    if payload.get("specVersion") not in ("materials_lab.tda.v0", "materials_lab.pipeline.v0"):
        raise AssertionError(f"specVersion mismatch: {payload.get('specVersion')!r}")
    if payload.get("backend") not in ("ripser", "ripser_cpu", "placeholder"):
        raise AssertionError(f"backend mismatch: {payload.get('backend')!r}")
    if "tda_features" not in payload:
        raise AssertionError("Missing tda_features in output.")
    if payload.get("errors") is not None:
        raise AssertionError(f"Pipeline returned errors: {payload.get('errors')}")

    return payload


def _run_geometry_mode(*, mode: str, input_csv: Path, out_path: Path, expected_points: int) -> None:
    p = run_cmd(
        [
            PY,
            "materials_lab_cli.py",
            "lab",
            "run-tda",
            "--material-id",
            "2dm-1",
            "--output",
            str(out_path),
            "--tda-backend",
            "placeholder",
            "--tda-geometry",
            mode,
            "--tda-num-points",
            str(int(expected_points)),
            "--max-radius",
            "1.0",
            "--max-dimension",
            "2",
        ]
    )
    if p.returncode != 0:
        raise AssertionError(
            f"Phase D smoke failed (geometry={mode}).\nSTDOUT:\n{p.stdout}\nSTDERR:\n{p.stderr}"
        )


def main() -> int:
    data_dir = REPO_ROOT / "data" / "smoke"
    data_dir.mkdir(parents=True, exist_ok=True)

    # Happy-path inputs:
    # Use existing repo smoke embedding file for compactness.
    input_csv = data_dir / "one_ok.csv"
    if not input_csv.exists():
        raise AssertionError(f"Required smoke input not found: {input_csv}")

    out_simple = data_dir / "tda_phase_d_ripser_simple.json"
    out_monte = Path("/tmp/tda_montecarlo.json")
    out_ulam = Path("/tmp/tda_ulam.json")

    _run_geometry_mode(mode="simple", input_csv=input_csv, out_path=out_simple, expected_points=32)
    _assert_tda_ok(out_simple, expected_points_count=32)

    _run_geometry_mode(
        mode="montecarlo", input_csv=input_csv, out_path=out_monte, expected_points=64
    )
    _assert_tda_ok(out_monte, expected_points_count=64)

    _run_geometry_mode(mode="ulam", input_csv=input_csv, out_path=out_ulam, expected_points=64)
    _assert_tda_ok(out_ulam, expected_points_count=64)

    # ---- Minimal end-to-end until quantum bundle (one happy path)
    nems_out = data_dir / "nems_phase_d.json"
    kpi_out = data_dir / "flatness_phase_d.json"
    bundle_out = data_dir / "quantum_bundle_phase_d.json"

    # lab compute-nems
    p_nems = run_cmd(
        [
            PY,
            "materials_lab_cli.py",
            "lab",
            "compute-nems",
            "--input-tda",
            str(out_monte),
            "--output",
            str(nems_out),
        ]
    )
    if p_nems.returncode != 0:
        raise AssertionError(f"compute-nems failed.\nSTDOUT:\n{p_nems.stdout}\nSTDERR:\n{p_nems.stderr}")

    # lab compute-flatness-kpi
    # Use the same contract shape as Phase C happy-path smoke:
    # - structureId, kagomeFlag, flatnessScoreApprox
    # (exporter tolerates missing physics fields and produces metricsStub anyway via stubs.)
    structures_in = data_dir / "structures_phase_d_min.json"
    structures_in.write_text(
        json.dumps(
            [
                {"structureId": "s_phase_d_1", "kagomeFlag": True, "flatnessScoreApprox": 0.8},
            ],
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    p_kpi = run_cmd(
        [
            PY,
            "materials_lab_cli.py",
            "lab",
            "compute-flatness-kpi",
            "--input",
            str(structures_in),
            "--output",
            str(kpi_out),
        ]
    )
    if p_kpi.returncode != 0:
        raise AssertionError(f"compute-flatness-kpi failed.\nSTDOUT:\n{p_kpi.stdout}\nSTDERR:\n{p_kpi.stderr}")

    # lab export-quantum-bundle
    p_bundle = run_cmd(
        [
            PY,
            "materials_lab_cli.py",
            "lab",
            "export-quantum-bundle",
            "--input-tda",
            str(out_monte),
            "--input-nems",
            str(nems_out),
            "--input-kpi",
            str(kpi_out),
            "--output",
            str(bundle_out),
        ]
    )
    if p_bundle.returncode != 0:
        raise AssertionError(
            f"export-quantum-bundle failed.\nSTDOUT:\n{p_bundle.stdout}\nSTDERR:\n{p_bundle.stderr}"
        )

    bundle = json.loads(bundle_out.read_text(encoding="utf-8"))
    if bundle.get("specVersion") != "materials_lab.quantum-bundle.v0":
        raise AssertionError(f"bundle.specVersion mismatch: {bundle.get('specVersion')!r}")

    if "temporalEnvelope" not in bundle:
        raise AssertionError("bundle missing temporalEnvelope")
    if "metricsStub" not in bundle:
        raise AssertionError("bundle missing metricsStub")

    metrics = bundle["metricsStub"]
    for k in ["coherenceApprox", "topologicalComplexityApprox", "candidateChronoHotspots"]:
        if k not in metrics:
            raise AssertionError(f"metricsStub missing key {k!r}")

    qp = bundle.get("quantumPayload")
    if not isinstance(qp, dict) or not qp:
        raise AssertionError("quantumPayload missing or empty")
    for k in ["DeCogerencSignature", "TemporalTransitionMetrics", "KEMContext"]:
        if k not in qp:
            raise AssertionError(f"quantumPayload missing key {k!r}")

    print("Phase D geometry modes (simple/montecarlo/ulam): OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
