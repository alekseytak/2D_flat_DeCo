# UND a/KEM Materials Lab over flat-band-2D fork — Implementation TODO

Based on `tasks.yaml` (created/updated in this repo) and current repo state.

## 1) Foundations
- [x] Create `tasks.yaml` with end-to-end plan.
- [ ] Add/extend project skeleton for new modules (tda, embeddings, nems, exports, CLI).
- [ ] Decide TDA backend (giotto-tda vs ripser vs gudhi) and pin in dependencies.
- [ ] Update `requirements.txt` (pin versions, add TDA + UMAP dependencies, add pyarrow/parquet if needed).

## 2) Data layer (extract-embeddings)
- [ ] Implement `load_material_embeddings()` API and unified embeddings store.
- [ ] Implement `compute_embeddings_and_flatness()` to produce parquet/CSV with columns:
  - `material_id, source_db, S_flat, z_M, tags...`
- [ ] Smoke test on a tiny subset.

## 3) TDA/Betti module (tda-betti-module)
- [ ] Implement VR complex + persistence diagrams + Betti profile functions:

  - VR filtration (Vietoris–Rips) over material embedding points.
  - Compute persistence diagrams for k=0,1,2.
  - Compute Betti profile β_k(ε) from diagrams.

- [ ] Add Betti/TDA features designed for “stable holes” heuristic:
  - reward stable β1 intervals (persistent loops)
  - penalize noisy/singletons persistence

- [ ] Add geometry/TPMS extension hooks (placeholder now):
  - allow passing mesh/graph/point clouds for later Betti(
TPMS).



  - VR filtration (Vietoris–Rips) over material embedding points.
  - Compute persistence diagrams for k=0,1,2.
  - Compute Betti profile β_k(ε) from diagrams.

- [ ] Add Betti/TDA features designed for “stable holes” heuristic:
  - reward stable β1 intervals (persistent loops)
  - penalize noisy/singletons persistence

- [ ] Add geometry/TPMS extension hooks (placeholder now):
  - allow passing mesh/graph/point clouds for later Betti(
TPMS).

  - `compute_vr_complex(points, max_radius, max_dimension)`
  - `compute_persistence_diagrams(points)`
  - `compute_betti_profile(diagrams)`
- [ ] Add a pipeline runner `run_tda_for_embeddings()` using UMAP embedding points.
- [ ] Output stable artifacts (JSON/CSV) with diagrams + Betti curves summary.

## 4) NEMS scoring
- [ ] Implement `compute_nems_for_all_materials()`.
- [ ] Implement placeholder/coarse implementation for `S_T2(M)` and ensure deterministic behavior.
- [ ] Implement normalization + sanity checks.

## 5) ATQEC integration
- [ ] Create `unda_atqec_bridge.py` with `simulate_signal_for_material()` placeholder.
- [ ] Implement mapping of `decogerenc_signature -> S_kem_decogerenc`.
- [ ] Add safe config-path handling (graceful fallback/mocked mode).

## 6) KEM/Unda JSON exports
- [ ] Implement JSON schemas:
  - `material-score.v0`
  - `kem.spacetime-limit-profile.v0` (optional)
  - `unda.material-lab-report.v0`
- [ ] Implement exporters `export_material_scores_json()` and optional `export_kem_temporal_payload()`.

## 7) CLI + demo
- [ ] Implement `materials_lab_cli.py` with commands:
  - `lab compute-embeddings`
  - `lab run-tda`
  - `lab compute-nems`
  - `lab export-json`
- [ ] Prepare a minimal smoke-test command sequence.
- [ ] (Optional) Add a Colab notebook template.

## Validation
- [ ] Import/compile smoke tests for all new modules.
- [ ] Deterministic unit tests for scoring/math utilities.
- [ ] Small dataset integration smoke test end-to-end.

