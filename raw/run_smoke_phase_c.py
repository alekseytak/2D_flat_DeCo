from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable


def run_cmd(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True)


def assert_contains(out: str, needle: str) -> None:
    if needle not in out:
        raise AssertionError(f"Expected to find {needle!r} in output, but did not.\n---OUTPUT---\n{out}\n------------")


def main() -> int:
    data_dir = REPO_ROOT / "data" / "smoke"
    data_dir.mkdir(parents=True, exist_ok=True)

    # ---- Negative: missing args
    p = run_cmd([PY, "materials_lab_cli.py", "lab", "load-2d-structures", "--output", str(data_dir / "x.json")])
    if p.returncode == 0:
        raise AssertionError("Expected non-zero exit code for missing --input in load-2d-structures")

    assert_contains(p.stderr + p.stdout, "requires --input and --output")

    # ---- Prepare happy-path inputs
    # Phase B-like TDA items (from contract)
    tda_path = data_dir / "tda_phase_c_ok.json"
    tda_path.write_text(
        json.dumps(
            [
                {
                    "material_id": "m1",
                    "source_db": "db",
                    "S_flat": 0.7,
                    "specVersion": "materials_lab.tda.v0",
                    "tda_backend": "placeholder",
                    "tdaSummary": {
                        "maxRadius": 1.0,
                        "maxDimension": 2,
                        "pointsCount": 64,
                        "betti0": 1,
                        "betti1": 0,
                        "betti2": 0,
                    },
                    "persistencePairs": [{"dim": 0, "birth": 0.0, "death": 0.3}],
                    "betti_profile": {"0": [1, 0], "1": [0, 0]},
                    "betti_features": {"beta1_occupancy": 0.0, "beta1_peakiness": 0.0},
                }
            ],
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    # NEMS items list (Phase A compute-nems wrapper expected to be list of items with NEMS key)
    nems_path = data_dir / "nems_phase_c_ok.json"
    nems_path.write_text(
        json.dumps(
            [
                {
                    "material_id": "m1",
                    "source_db": "db",
                    "S_flat": 0.7,
                    "S_betti": 0.1,
                    "S_T2": 0.0,
                    "S_kem_decogerenc": 0.0,
                    "NEMS": 0.5,
                }
            ],
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    # flatness KPI items
    kpi_path = data_dir / "kpi_phase_c_ok.json"
    kpi_path.write_text(
        json.dumps(
            [
                {
                    "specVersion": "materials_lab.flatness-kpi.v0",
                    "structureId": "s1",
                    "kagomeFlag": True,
                    "flatnessScoreApprox": 0.8,
                    "notes": "deterministic stub value (no ML/physics)",
                }
            ],
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    # ---- Minimal negative: compute-flatness-kpi with missing bandwidthApprox/dosPeakApprox
    # Goal: ensure CLI does not crash; implementation should fall back to deterministic stub.
    structures_path_bad = data_dir / "structures_phase_c_kpi_bad_missing_bandwidth.json"
    structures_path_bad.write_text(
        json.dumps(
            [
                {
                    "structureId": "s_missing_bandwidth",
                    "kagomeFlag": False,
                    # bandwidthApprox/dosPeakApprox intentionally missing
                }
            ],
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    kpi_path_bad = data_dir / "kpi_phase_c_bad_missing_bandwidth.json"
    p = run_cmd(
        [
            PY,
            "materials_lab_cli.py",
            "lab",
            "compute-flatness-kpi",
            "--input",
            str(structures_path_bad),
            "--output",
            str(kpi_path_bad),
        ]
    )
    if p.returncode != 0:
        raise AssertionError(
            f"Expected compute-flatness-kpi to succeed even for missing bandwidthApprox/dosPeakApprox.\nSTDOUT:\n{p.stdout}\nSTDERR:\n{p.stderr}"
        )

    kpis_bad = json.loads(kpi_path_bad.read_text(encoding="utf-8"))
    if not isinstance(kpis_bad, list) or len(kpis_bad) != 1:
        raise AssertionError("Expected exactly one KPI item for the negative missing-bandwidth case")

    bad_item = kpis_bad[0]
    if bad_item.get("structureId") != "s_missing_bandwidth":
        raise AssertionError("Negative case: structureId mismatch")

    # Fallback should not use physics-inspired notes
    if "physics-inspired approximate score" in str(bad_item.get("notes", "")):
        raise AssertionError("Negative case: expected deterministic fallback notes, not physics-inspired notes")

    # ---- Happy-path export-quantum-bundle
    out_bundle = data_dir / "quantum_bundle_phase_c_ok.json"
    p = run_cmd(
        [
            PY,
            "materials_lab_cli.py",
            "lab",
            "export-quantum-bundle",
            "--input-tda",
            str(tda_path),
            "--input-nems",
            str(nems_path),
            "--input-kpi",
            str(kpi_path),
            "--output",
            str(out_bundle),
        ]
    )
    if p.returncode != 0:
        raise AssertionError(f"Expected export-quantum-bundle to succeed.\nSTDOUT:\n{p.stdout}\nSTDERR:\n{p.stderr}")

    bundle = json.loads(out_bundle.read_text(encoding="utf-8"))
    # contract checks (minimal)
    if bundle.get("specVersion") != "materials_lab.quantum-bundle.v0":
        raise AssertionError(f"bundle.specVersion mismatch: {bundle.get('specVersion')!r}")

    if "quantumPayload" not in bundle:
        raise AssertionError("bundle missing quantumPayload")
    qp = bundle["quantumPayload"]
    for k in ["DeCogerencSignature", "TemporalTransitionMetrics", "KEMContext"]:
        if k not in qp:
            raise AssertionError(f"quantumPayload missing key {k!r}")

    print("Phase C smoke tests (negative + happy-path stub export): OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
