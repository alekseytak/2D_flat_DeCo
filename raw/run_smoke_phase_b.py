from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable


def run_cmd(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([PY, *args], cwd=REPO_ROOT, capture_output=True, text=True)


def assert_contains(output: str, needle: str) -> None:
    if needle not in output:
        raise AssertionError(f"Expected {needle!r} in output:\n{output}")


def main() -> int:
    data_dir = REPO_ROOT / "data" / "smoke"
    data_dir.mkdir(parents=True, exist_ok=True)

    bad_csv = data_dir / "bad_zm.csv"
    bad_csv.write_text(
        "material_id,source_db,S_flat,z_M\n"
        "m1,db,0.5,not_a_list\n",
        encoding="utf-8",
    )
    empty_csv = data_dir / "empty.csv"
    empty_csv.write_text("material_id,source_db,S_flat,z_M\n", encoding="utf-8")
    missing_cols_csv = data_dir / "missing_cols.csv"
    missing_cols_csv.write_text("material_id,source_db,z_M\nm1,db,[]\n", encoding="utf-8")

    # CSV validation belongs to compute-embeddings. run-tda now accepts a
    # material id and generates the deterministic point cloud through the
    # current pipeline contract.
    for path, needle in [
        (bad_csv, "Failed to load embeddings"),
        (empty_csv, "Embeddings dataset is empty"),
        (missing_cols_csv, "Missing flatness score column"),
    ]:
        p = run_cmd(["materials_lab_cli.py", "lab", "compute-embeddings", "--input", str(path), "--output", str(data_dir / "bad.csv")])
        if p.returncode == 0:
            raise AssertionError(f"Expected non-zero exit code for {path.name}")
        assert_contains(p.stderr + p.stdout, needle)

    missing = data_dir / "does_not_exist.csv"
    p = run_cmd(["materials_lab_cli.py", "lab", "compute-embeddings", "--input", str(missing), "--output", str(data_dir / "missing.csv")])
    if p.returncode == 0:
        raise AssertionError("Expected non-zero exit code for missing embeddings file")
    assert_contains(p.stderr + p.stdout, "Embeddings file not found")

    # Current run-tda contract: one material id produces one object, not a list.
    out = data_dir / "tda_one_ok.json"
    p = run_cmd([
        "materials_lab_cli.py", "lab", "run-tda", "--material-id", "m_ok",
        "--output", str(out), "--tda-backend", "placeholder",
        "--tda-num-points", "32", "--max-radius", "1.0", "--max-dimension", "2",
    ])
    if p.returncode != 0:
        raise AssertionError(f"run-tda failed:\n{p.stdout}\n{p.stderr}")

    payload = json.loads(out.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise AssertionError("run-tda output must be a JSON object")
    for key in ["specVersion", "material_id", "backend", "tda_features", "nems", "quantum_bundle"]:
        if key not in payload:
            raise AssertionError(f"run-tda output missing {key!r}")
    if payload["material_id"] != "m_ok":
        raise AssertionError("run-tda material_id mismatch")

    print("Phase B smoke tests (current CLI validation + TDA contract): OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
