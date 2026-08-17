# Implementation TODO — Unda/KEM Materials Lab over flat-band-2D fork

This file tracks implementation steps after we created:
- `tasks.yaml`
- `UNDaKEMMaterialsLab_TODO.md`

## Phase A — minimal runnable skeleton
- [ ] A1: create python package structure under `unda_kem_materials_lab/` (or `src/`) with submodules:
  - `tda/`
  - `embeddings/`
  - `nems/`
  - `exports/`
  - `cli/`
- [ ] A2: add `materials_lab_cli.py` with commands (initially: help + stub execution + clear errors if inputs missing)
- [ ] A3: add `tda/betti.py` with placeholder implementations that are deterministic and unit-testable (no heavy deps required yet)

## Phase B — integrate existing flatness score + existing data IO
- [ ] B1: add `embeddings/material_embeddings_io.py` defining `load_material_embeddings()` API reading expected CSV/parquet schema (even if empty)
- [ ] B2: add `nems/scores.py` with `compute_nems_for_all_materials()` that combines `S_flat` + placeholder Betti/KEM until real TDA lands

## Phase C — real TDA/Betti implementation
- [ ] C1: choose TDA backend (giotto-tda or ripser) based on what can be installed in your environment
- [ ] C2: implement:
  - `compute_vr_complex(points, max_radius, max_dimension)`
  - `compute_persistence_diagrams(points)`
  - `compute_betti_profile(diagrams)`
- [ ] C3: add smoke test producing outputs from synthetic point clouds

## Phase D — NEMS + JSON exports
- [ ] D1: implement stable-hole heuristic for `S_betti`
- [ ] D2: implement `material-score.v0` and `unda.material-lab-report.v0` exporters

## Validation
- [ ] V1: run `python -m py_compile` for all new modules
- [ ] V2: run minimal CLI smoke tests (help, stubs, synthetic TDA test)

