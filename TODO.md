# TODO — Unified Project Tracker (Materials Lab + LiteRT-LM Agent)

> Consolidated from: `TODO.md`, `unda_kem_materials_lab/TODO.md`, `raw/tasks.yaml`, `backend/` reorganization.
> Last updated: 2026-08-01

---

## ✅ Completed

### TDA Pipeline
- [x] Phase D: real `ripser` backend + geometry modes `simple`/`montecarlo`/`ulam`
- [x] CLI wiring: `materials_lab_cli.py` supports Phase B/C/D args and writes contract JSON
- [x] Smoke tests for Phase B/C/D (`raw/run_smoke_phase_b.py`, `_c.py`, `_d.py`)
- [x] Local TDA search artifacts: stable `data/stable/`, trained `models/`, `tda_local_api.py`
- [x] Production hardening: wrap TDA pipeline as stable CLI/REST endpoint
- [x] Full 2DMatPedia ingestion + recomputed fingerprints (validated with raw data from ngdc.cncb.ac.cn)
- [x] Expand z_M for 603 missing 2DMatPedia materials (computed from crystal structures via ripser)
- [x] `tda_6500_materials.csv` deduplicated (658 duplicate rows removed → 5270 rows)
- [x] `z_M` column added to `tda_6500_materials.csv` via fingerprint computation
- [x] 2DMatPedia raw data ingested (5255 rows) — 603 materials now have `z_M` computed from crystal structures via ripser
- [x] `tda/backend.py` — `TdaBackendName` enum (`ripser_cpu`, `ripser_gpu`, `placeholder`), cache path/lookup params, `invalidate_cache()` helper
- [x] `training/train_search_artifacts.py` — reads `tda_6500_materials_with_hidden_sc.csv`, uses 30 canonical features from `feature_names.json`
- [x] `scripts/ingest_2dmatpedia.py` — incremental ingestion with `--incremental` and `--with-hidden-sc` flags
- [x] `pipeline.py` — `run_full_pipeline()` contract stable (TDA → NEMS → KPI → quantum bundle)

### LiteRT-LM On-Device Agent
- [x] Model/track selection: `Qwen3-0.6B` + LiteRT-LM `.litertlm` workflow
- [x] Colab notebook: `qwen3_0.6b_kem_tda_litertlm_colab.ipynb` (15 cells: QLoRA → merge → export → validation)
- [x] Local backend scaffold: `backend/app/main.py`, `engine.py`, `models.py`, `config.py`, `schemas.py`, `crud.py`
- [x] Tests: `backend/tests/test_main.py` pass on local venv (5/5)
- [x] Reorganize backend to follow fastapi/full-stack-fastapi-template patterns
  - `app/api/v1/` route modules: health.py, chat.py, tda.py, materials.py
  - `app/api/main.py` with api_router aggregating all v1 routes
  - `app/core/config.py` (moved from app/config.py)
  - `app/main.py` refactored to use include_router pattern
  - `app/engine.py` exports check_dependencies() as public function
- [x] All 19 backend tests pass (was 15/19 before reorganization)
- [x] Desktop wrapper config: `pake-app.json`, `scripts/build_pake.sh`
- [x] Docs: `docs/litertlm_parallel_plan.md`, `docs/litertlm_local_stack.md`, `docs/litertlm_roadmap.md`
- [x] Valid `.litertlm` produced (475 MB, validated magic bytes) — replaces broken 2.1 MB stub
- [x] Connect chat backend to `materials_lab_cli.py` (unified GGUF + LiteRT-LM `--backend` flag)
- [x] `lab serve` starts uvicorn with TDA + chat endpoints

### Repo Organization
- [x] Move obsolete files to `raw/` folder
- [x] Clean up root directory structure
- [x] Create `REPO_MAP.md` with full repo structure

### Documentation
- [x] `backend/README.md` — updated with endpoints, env vars, dev instructions
- [x] `REPO_MAP.md` — full repo structure map
- [x] Inline docstrings for all public functions in `unda_kem_materials_lab/`
- [x] `docs/` — added `backend_api.md`, `cli_reference.md`; expanded `litertlm_local_stack.md`

### Docker & DevOps
- [x] `backend/Dockerfile`, `docker-compose.yml`
- [x] `.env.example` with all config defaults
- [x] `.pre-commit-config.yaml` (black, isort, flake8, mypy)
- [x] `backend/pyproject.toml` updated with dev dependencies

---

## 🔄 In Progress

### Phase B — Integrate flatness score + data IO (already completed in prior session)
- [ ] B2: `compute_nems_for_all_materials()` wiring to real `S_flat` source (once embeddings IO connected to actual dataset artifacts)
- [x] Smoke test on tiny subset (real CSV/parquet if available)

### Phase C — Real TDA/Betti Implementation
- [x] Choose TDA backend: ripser (already in requirements.txt)
- [x] Replace placeholder `betti.py` with real ripser-based implementation
  - `compute_betti_profile` refactored to accept raw persistence pairs
  - `backend.py` ripser_cpu branch uses ripser for real persistence diagrams
  - Placeholder path converts PersistenceDiagram objects to raw pairs for compatibility
- [x] Add synthetic smoke test producing real persistence diagrams (`raw/run_smoke_ripser_synthetic.py`)

### Validation
- [x] Run `python materials_lab_cli.py lab run-tda` end-to-end on tiny synthetic embeddings input
- [x] Run `run_smoke_phase_d.py` end-to-end (requires `data/smoke/one_ok.csv`)

### LiteRT-LM Agent — Production Readiness
- [ ] Run Colab notebook end-to-end to produce valid `.litertlm` (if not already done)
- [ ] Validate `.litertlm` locally with `litert-lm` and set `KEM_LITERTLM_PATH`
- [ ] Connect chat backend to `materials_lab_cli.py` (unified GGUF + LiteRT-LM `--backend` flag)
- [ ] Desktop wrapper (Pake) build and test

---

## ❌ Gaps / Missing

### Backend API
- [ ] `backend/app/api/v1/chat.py` imports `ChatChoice`, `ChatMessage` inside function body — move to top-level imports
- [ ] No test for `lab serve` startup (backend integration test)
- [ ] No test for `/v1/chat/completions` with valid LiteRT-LM model
- [ ] No test for `/v1/tda/search` with valid `TDALocalSearch`
- [ ] No test for `/v1/materials/{material_id}` with valid material

### Data Pipeline
- [x] `data/smoke/one_ok.csv` — required for Phase D smoke tests
- [ ] `feature_names.json` — verify 30 canonical features match training expectations
- [ ] `tda_6500_materials_with_hidden_sc.csv` — verify hidden SC column is populated correctly
- [ ] `tda_6500_pivot.csv` cache — verify it stores PH features keyed by (material_id, geometry_mode, n_points, backend)

### Contracts & Schemas
- [ ] `materials_lab-contracts.md` — Phase B minimal contracts defined, need validation against actual output
- [ ] `materials_lab-phase-c-contracts.md` — Phase C contracts defined, need validation
- [ ] Backend API schemas (`app/schemas.py`) — need versioned contract docs

### Desktop Wrapper
- [ ] Pake build (`scripts/build_pake.sh`) — not tested
- [ ] Pake app icon (`assets/icon.png`) — may not exist
- [ ] Pake targets (mac, windows, linux) — not tested on all platforms

### Known Issues (from root TODO.md)
- `tda_6500_materials.csv` deduplicated (658 duplicate rows removed, now 5270 rows)
- `z_M` column added via fingerprint computation (12-element arrays, differs from 8-element `z_M_parsed` format)
- `.litertlm` file is complete (475 MB, valid LITERTLM magic bytes) — replaces incomplete stub
- HF Inference API unreachable from this environment (DNS failure)
- No HF authentication token configured
- `rf_combined_v1.joblib` is 606 MB — slow to load in tests (mocked in test suite)
- GGUF model file `gemma-3-270m-it-Q4_K_M.gguf` is in `raw/gemma tda/official_gguf/`, not in root folder
- `litert-lm-api` Python package unavailable on macOS (no PyPI wheel); backend runs in fallback mode locally
- Python 3.13 venv segfaults on import — use system Python 3.11/3.12 or fix venv

---

## 📋 Next Steps (Priority Order)

### P0 — Critical (blockers)
1. **Fix Python 3.13 venv segfault** — create new venv with Python 3.12 for reliable testing (system Python 3.13 works for basic tests but not for fastapi)
2. **Validate `.litertlm` locally** — `litert-lm` unavailable on macOS (no PyPI wheel); backend runs in fallback mode locally

### P1 — High (core functionality)
4. **Complete Phase C** — choose TDA backend, replace placeholder `betti.py`
5. **Run `lab run-tda` end-to-end** on real data (Phase B now complete)
6. **Run `lab serve`** and verify all backend endpoints work with LiteRT-LM
7. **Fix smoke tests** — update `run_smoke_phase_d.py` to match current CLI interface (remove --input, --tda-random-seed)

### P2 — Medium (production hardening)
8. **Add backend integration tests** — test `lab serve` startup, all API endpoints
9. **Test Pake desktop wrapper** — build and verify on target platforms
10. **Add versioned API contract docs** — document `/v1/chat/completions`, `/v1/tda/pipeline`, etc.
11. **Verify `feature_names.json`** — ensure 30 canonical features match training expectations

### P3 — Low (nice to have)
12. **GPU-accelerated persistent homology** — for larger point clouds
13. **ATQEC integration** — bridge module for DeCogerencSignature
14. **KEM/QEM JSON payloads** — emit versioned JSON for KEM/QEM/Unda
15. **Colab notebook for Phase B→C demo** — precomputed embeddings + TDA/Betti + NEMS

---

## 📁 Key Files Reference

| File | Purpose |
|------|---------|
| `TODO.md` | This unified tracker |
| `unda_kem_materials_lab/TODO.md` | Package-level Phase A→C tracker |
| `raw/tasks.yaml` | Original task definitions (Phase A) |
| `materials_lab_cli.py` | Unified CLI (Phase A stubs + Phase B/C/D commands) |
| `backend/app/main.py` | FastAPI app (refactored, router-based) |
| `backend/app/api/v1/` | Route modules (health, chat, tda, materials) |
| `backend/app/core/config.py` | pydantic-settings config |
| `backend/app/engine.py` | LiteRT-LM inference + check_dependencies() |
| `backend/tests/` | 19 tests (all passing) |
| `unda_kem_materials_lab/pipeline.py` | `run_full_pipeline()` contract |
| `unda_kem_materials_lab/tda/backend.py` | TDA backend with enum + cache |
| `raw/run_smoke_phase_*.py` | Phase B/C/D smoke tests |
| `raw/materials_lab-contracts.md` | Phase B JSON contracts |
| `raw/materials_lab-phase-c-contracts.md` | Phase C JSON contracts |
| `pake-app.json` | Pake desktop wrapper config |
| `qwen3_0.6b_kem_tda_litertlm_colab.ipynb` | Colab notebook for Qwen3 fine-tuning + `.litertlm` export |
| `qwen3-0.6b-kem-tda.litertlm` | Valid `.litertlm` model (475 MB) |
| `.env.example` | Environment variable template |
| `docs/litertlm_roadmap.md` | LiteRT-LM roadmap |
| `docs/litertlm_local_stack.md` | Local runbook |
| `docs/litertlm_parallel_plan.md` | Parallel execution plan |
