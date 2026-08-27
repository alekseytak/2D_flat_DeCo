# TODO — Unified Project Tracker (Materials Lab + LiteRT-LM Agent)

> Consolidated from: `TODO.md`, `unda_kem_materials_lab/TODO.md`, `raw/tasks.yaml`, `backend/` reorganization.
> Last updated: 2026-08-17

---

## ✅ Completed

### TDA Pipeline (Phases A–D)
- [x] Phase A: CLI scaffolding (`materials_lab_cli.py`) with `lab` command group
- [x] Phase B: flatness score + data IO wiring (`compute_nems_for_all_materials`)
- [x] Phase C: real `ripser` TDA backend; placeholder `betti.py` replaced with a
      ripser-based implementation (`compute_betti_profile`, `backend.py` `ripser_cpu` branch)
- [x] Phase D: geometry modes `simple` / `montecarlo` / `ulam` + synthetic smoke tests
- [x] `tda_6500_materials.csv` deduplicated (658 dupes → 5270 rows) and `z_M` computed via ripser
- [x] 2DMatPedia ingestion (5255 rows); 603 materials gained `z_M` from crystal structures
- [x] Local search artifacts: `data/stable/`, `models/`, `tda_local_api.py`
- [x] `pipeline.py` — `run_full_pipeline()` contract stable (TDA → NEMS → KPI → quantum bundle)
- [x] `tda/backend.py` — `TdaBackendName` enum (`ripser_cpu`, `ripser_gpu`, `placeholder`) + cache

### Backend (FastAPI)
- [x] Scaffold `backend/app/` (main, engine, models, config, schemas, crud)
- [x] Router-based layout: `app/api/v1/{health,chat,tda,materials}.py` + `app/api/main.py`
- [x] `app/core/config.py` (pydantic-settings), `app/engine.py` with `check_dependencies()`
- [x] GGUF (llama.cpp) backend — real on-device chat when LiteRT-LM is unavailable
- [x] Desktop wrapper config (`pake-app.json`, `scripts/build_pake.sh`)
- [x] `backend/Dockerfile`, `docker-compose.yml`, `backend/pyproject.toml`

### Tests
- [x] Unit tests: `tests/test_pipeline_critical_fix.py` (5/5), `tests/test_data_contracts.py`
- [x] Backend tests: `backend/tests/` — 46 passed, 1 skipped, 1 xfailed
- [x] Integration tests added: `backend/tests/test_integration.py` (startup + all endpoints),
      `backend/tests/test_schemas.py` (Pydantic contract validation)

### Contracts & Schemas
- [x] Versioned API contract docs published: `docs/api_contracts.md` (API v0.1.0),
      covering `/health`, `/v1/chat/completions`, `/v1/tda/pipeline`,
      `/v1/tda/search`, `/v1/materials/{id}`

### Repo hygiene (audit fixes)
- [x] `.gitignore` created — excludes `.env`, `.venv/`, `__pycache__/`, `*.gguf`,
      `*.safetensors`, `.kilo/`, `.blackbox/`, `data/`, `raw/`, logs, build artifacts
- [x] Real API key removed from `.env`; `.env.example` retained as template
- [x] Legacy `1.`–`6.` module files deleted from index (archived under `raw/`)
- [x] `.env.example` documents all config defaults

---

## 🔄 In Progress

### LiteRT-LM Agent — Production Readiness
- [ ] Run Colab QLoRA notebook end-to-end to produce a valid `.litertlm`
      (BLOCKED: needs cloud GPU; current file is a 2 MB stub with correct magic)
- [ ] Validate `.litertlm` locally with `litert-lm` (BLOCKED: no macOS PyPI wheel)
- [ ] Pake desktop wrapper — macOS build works (needs >10 min Rust/Tauri compile
      + running backend at :8000); **cross-platform (windows/linux) builds are NOT possible
      from this Apple-Silicon macOS machine** (no cross-compile)

---

## ❌ Gaps / Missing (open)

### Contracts & Schemas
- [x] Validate `docs/contracts/materials_lab-contracts.md` and `docs/contracts/materials_lab-phase-c-contracts.md`
      against actual pipeline output (2026-08-27; current envelope documented)

### Data Pipeline
- [ ] `tda_6500_pivot.csv` cache lacks runtime cache-key columns (runtime cache contract tested separately;
      source artifact is absent in this checkout, so migration remains deferred)

### Desktop Wrapper
- [ ] Pake targets (mac, windows, linux) not tested on all platforms

---

## ⚠️ Known Issues
- `litert-lm` has no macOS PyPI wheel → backend runs in GGUF/Anthropic fallback locally.
- `rf_combined_v1.joblib` is 606 MB — slow to load; mocked in tests.
- GGUF model `gemma3_tda_model_q4_k_m.gguf` (261 MB) is gitignored, not in repo.
- Python 3.13 venv can segfault on some imports — use 3.11/3.12 for the full stack.
- `raw/` (1 GB archive) and `data/` are gitignored by design.

---

## 📋 Next Steps (Priority Order)

### 2026-08-27 — Upstream review and direct atomic topology
- [x] Проверить upstream `Anupam-Bh/ML_2D_flat_band` и зафиксировать provenance
- [x] Выявить рассинхронизацию старого Phase B contract с текущим pipeline output
- [x] Запустить canonical graphene `2dm-578` и подтвердить текущий embedding-derived baseline
- [x] Синхронизировать документацию current pipeline contract с фактическим JSON output
- [x] Реализовать canonical `AtomicStructure` loader для 2dmatpedia
- [x] Добавить periodic minimum-image TDA для атомных координат без изменения embedding baseline
- [x] Добавить regression-тесты atomic TDA и проверить CLI-опцию `--atomic-structure`

См. подробный отчёт: `docs/UPSTREAM_REVIEW_2026-08-27.md`.

### P1 — High
1. Generate versioned API contract docs from `app/schemas.py`.
2. Validate Phase B/C contract markdown against real `run_full_pipeline()` output.
3. Build & smoke-test the Pake desktop wrapper on at least macOS.

### P2 — Medium
4. GPU run of the Colab QLoRA notebook → real `.litertlm` (lifts the LiteRT-LM blockers).
5. Expand backend integration tests (auth, rate limiting, error payloads).

### P3 — Low / Nice to have
6. GPU-accelerated persistent homology for larger point clouds.
7. ATQEC integration bridge for DeCoGerencSignature.
8. KEM/QEM versioned JSON payloads.
9. Colab notebook for a Phase B→C demo.

---

## 📁 Key Files Reference

| File | Purpose |
|------|---------|
| `materials_lab_cli.py` | Unified CLI (`lab run-tda`, `lab serve`, …) |
| `backend/app/main.py` | FastAPI app (router-based) |
| `backend/app/api/v1/` | Route modules (health, chat, tda, materials) |
| `backend/app/core/config.py` | pydantic-settings config |
| `backend/app/engine.py` | Inference engine + `check_dependencies()` |
| `backend/app/schemas.py` | Pydantic request/response models |
| `backend/tests/` | 46 backend tests (unit + integration) |
| `unda_kem_materials_lab/pipeline.py` | `run_full_pipeline()` contract |
| `unda_kem_materials_lab/tda/backend.py` | TDA backend enum + cache |
| `tda_local_api.py` | Local TDA search engine |
| `raw/run_smoke_phase_*.py` | Phase B/C/D smoke tests |
| `.env.example` | Environment variable template |
| `docs/` | API / CLI references, LiteRT-LM runbooks |
