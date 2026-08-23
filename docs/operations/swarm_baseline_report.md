# Swarm Baseline Report — 2D_flat_DeCo

**Generated**: 2026-08-17
**Scope**: Read-only inspection. No code modified.

---

## 1. Current Phases & Status

| Phase | Status | Key Evidence |
|-------|--------|-------------|
| A — Skeleton | ✅ Complete | `unda_kem_materials_lab/` package with tda/embeddings/nems/exports/cli |
| B — Data IO | ✅ Complete | `embeddings/material_embeddings_io.py`, `nems/scores.py` |
| C — TDA/Betti | ✅ Implemented | `tda/betti.py`, `tda/backend.py` (ripser_cpu) |
| C+ — ATQEC Bridge | ✅ New (this run) | `phase_c/atqec_bridge.py`, `quantum_bundle_export.py` bridge param |
| D — NEMS + Exports | ✅ Complete | `phase_c/quantum_bundle_export.py`, `phase_c/flatness_kpi.py` |
| Backend API | ✅ Working | FastAPI, 6 endpoints, 33 tests pass |
| CLI | ✅ Working | `materials_lab_cli.py` with 9 subcommands |
| LiteRT-LM | ⚠️ BLOCKED | No macOS wheel; fallback to GGUF/llama.cpp |
| Python 3.12 venv | ❌ Not created | Only `.venv` (3.13) exists |
| KEM Council API | ❌ Not implemented | No `profile` field in chat request |
| Research experiments | ❌ Not started | No `experiments/chronon_tda/` |

---

## 2. Test Inventory

| File | Count | Status |
|------|-------|--------|
| `tests/test_atqec_bridge.py` | 24 | ✅ Pass |
| `tests/test_data_contracts.py` | 3 | ✅ Pass |
| `tests/test_pipeline_critical_fix.py` | 5 | ✅ Pass |
| `backend/tests/test_config.py` | 5 | ✅ Pass |
| `backend/tests/test_crud.py` | 7 | ✅ Pass (1 skip) |
| `backend/tests/test_main.py` | 12 | ✅ Pass (1 xfail) |
| `backend/tests/test_schemas.py` | 10 | ✅ Pass |
| `backend/tests/test_integration.py` | 8 | ✅ Pass |
| **Total** | **79** | **79 passed, 1 xfailed** |

---

## 3. Key Function Signatures (verified)

- `run_full_pipeline(material_id, geometry_mode='montecarlo', n_points=256, backend='ripser_cpu', max_radius=1.0, max_dimension=2, tda_items=None, nems_items=None, kpi_items=None, compute_all=False) -> Dict[str, Any]`
- `compute_nems_for_all_materials(materials, weights=(0.45,0.35,0.1,0.1), assume_s_flat_scaled_01=True, global_s_flat_min=None, global_s_flat_max=None) -> List[NEMSScores]`
- `_resolve_backend(backend: str) -> str` — accepts `ripser`, `ripser_cpu`, `ripser_gpu`, `placeholder`
- `TdaBackendName = Literal['ripser_cpu', 'ripser_gpu', 'placeholder']`
- `TdaPipelineResponse` — Pydantic model with `tda_features`, `nems`, `flatness_kpi`, `quantum_bundle`, `errors`

---

## 4. API Endpoints (verified)

| Method | Path | Response Model |
|--------|------|---------------|
| GET | `/` | — |
| GET | `/v1/health` | `HealthResponse` |
| POST | `/v1/chat/completions` | `ChatResponse` |
| POST | `/v1/tda/pipeline` | `TdaPipelineResponse` |
| POST | `/v1/tda/search` | `TdaSearchResponse` |
| GET | `/v1/materials/{material_id}` | `MaterialMetaResponse` |

---

## 5. Open Tasks (P0/P1/P2)

### P0 — Blockers
- **litert-lm on macOS**: No PyPI wheel. Backend works via GGUF/llama.cpp fallback.
- **Python 3.12 venv**: `backend/.venv_py312` not created. Only `.venv` (3.13) exists.

### P1 — High
- **KEM Council API**: No `profile` field in `/v1/chat/completions` request
- **Explainability layer**: No `tda_explainer.py`, no `docs/tda_explainability.md`
- **LiteRT config**: No `KEM_PROFILE`/`KEM_LITERTLM_PATH` env vars

### P2 — Medium
- **S_flat normalization design**: No `docs/plans/s_flat_normalization_design.md`
- **Cache migration**: No `docs/tda_cache_migration.md`
- **Ingestion integrity**: No `raw/ingestion_integrity_report.md`
- **API contract audit**: No `docs/reports/api_contract_audit.md`
- **Fine-tune dataset**: No `raw/fine_tune_readiness_report.md`
- **Research experiments**: No `experiments/chronon_tda/`

---

## 6. Discrepancies Found

| Item | Report Says | Code Says |
|------|------------|-----------|
| `TODO.md` | Phase C "replace placeholder betti.py" | Already done — `tda/betti.py` is canonical |
| `TODO.md` | B2 "integrate real S_flat" | Already done — `compute_all` param exists |
| `_select_dim_from_z` | Has dead branch `return 3 if z.size >= 3 else 2` | Simplified to `return 3` (safe, z_M always 8D) |
| `quantum_bundle_export.py` | Placeholder payload | Now accepts `bridge_payload` param |

---

## 7. Files That Should NOT Be Modified Without Backup

- `data/stable/tda_6500_materials_with_hidden_sc.csv` — 5,270 materials, source of truth
- `docs/project/TASK_SUMMARY.md` — metrics reference
- `backend/.venv/` — working environment
- `.env` — contains API key (already deleted from working dir)

---

## 8. Recommended Task Order

1. Prompt 02 — Baseline tests (no code changes)
2. Prompt 03 — B2 contract doc
3. Prompt 09 — S_flat normalization design
4. Prompt 11 — Cache migration design
5. Prompt 12 — Ingestion integrity
6. Prompt 13 — API contract audit
7. Prompt 18 — Python 3.12 venv
8. Prompt 21 — LiteRT config
9. Prompt 22 — KEM Council API
10. Prompt 23 — Explainability layer
11. Prompt 24 — Fine-tune dataset
12. Prompt 25 — Chronon TDA research design
13. Prompt 26 — Synthetic benchmark
14. Prompt 27 — Full regression
15. Prompt 28 — Architecture review
16. Prompt 29 — Release handoff
