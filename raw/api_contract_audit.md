# API Contract Audit Report

**Project:** 2D_flat_DeCo -- KEM/TDA Materials Lab
**Date:** 2026-08-23
**Scope:** All public FastAPI endpoints in `backend/app/api/v1/`

---

## 1. Endpoint Contract Tables

### 1.1 `GET /v1/health`

| Endpoint | Request source/schema | Success schema | Error schema | Data dependencies | LLM dependency | Source of truth | Tests | Docs match |
|----------|----------------------|----------------|--------------|-------------------|----------------|-----------------|-------|------------|
| `GET /v1/health` | None (GET) | `HealthResponse` (status, tda_pipeline, litert_lm, gguf) | None (always 200) | TDA pipeline availability, `litert_lm` import, `llama_cpp` import | Indirect (reports `litert_lm` availability) | `backend/app/schemas.py:HealthResponse` | `test_main.py::test_health` | Yes |

**Notes:** Always returns 200. `litert_lm` reflects import availability, not model load status.

---

### 1.2 `POST /v1/chat/completions`

| Endpoint | Request source/schema | Success schema | Error schema | Data dependencies | LLM dependency | Source of truth | Tests | Docs match |
|----------|----------------------|----------------|--------------|-------------------|----------------|-----------------|-------|------------|
| `POST /v1/chat/completions` | `ChatRequest` (model, messages, temperature, max_tokens, stream, profile) | `ChatResponse` (id, choices, usage, model_profile, model_status) | HTTP 422 (validation), 500 (generation error) | `KEM_PROFILE`, `KEM_LITERTLM_*`, `ANTHROPIC_*` env vars | **Direct** -- primary function | `backend/app/api/v1/chat.py`, `backend/app/schemas.py:ChatRequest/ChatResponse`, `backend/app/models.py:Usage` | `test_profile_routing.py`, `test_usage.py` | Mostly |

**Usage token contract (actual):**
- `usage` is `Usage` model (Pydantic) with fields: `prompt_tokens`, `completion_tokens`, `source` (provider|estimated|unavailable), `total_tokens` (computed property)
- `source` in {provider, estimated, unavailable}
- Anthropic: maps `input_tokens` to `prompt_tokens`, `output_tokens` to `completion_tokens`
- Fallback/LiteRT unavailable: all zeros, `source="unavailable"`
- `model_profile` and `model_status` included in response

**Docs match:** Docs updated with `source` field, `model_profile`, `model_status`, Anthropic mapping.

---

### 1.3 `POST /v1/tda/pipeline`

| Endpoint | Request source/schema | Success schema | Error schema | Data dependencies | LLM dependency | Source of truth | Tests | Docs match |
|----------|----------------------|----------------|--------------|-------------------|----------------|-----------------|-------|------------|
| `POST /v1/tda/pipeline` | `TdaPipelineRequest` (material_id, geometry_mode, n_points, backend, max_radius, max_dimension) | `TdaPipelineResponse` | HTTP 404 (material not found), 500 (pipeline error) | `unda_kem_materials_lab.pipeline.run_full_pipeline`, `data/stable/tda_6500_materials_with_hidden_sc.csv` | **None** (pure TDA) | `backend/app/schemas.py:TdaPipelineResponse`, `unda_kem_materials_lab/pipeline.py:run_full_pipeline` | `test_integration.py`, `test_pipeline_critical_fix.py` | Yes |

**Response fields (actual from `run_full_pipeline`):**
- `specVersion`, `material_id`, `geometry_mode`, `n_points`, `backend` -- strings/ints
- `tda_features` -- `list[dict]` (always list, even single-material)
- `nems` -- `list[dict]` (keys: material_id, source_db, s_flat, s_betti, s_t2, s_kem_decogerenc, nems)
- `flatness_kpi` -- `list[dict]` (keys: specVersion, structureId, kagomeFlag, flatnessScoreApprox, notes)
- `quantum_bundle` -- `dict`
- `errors` -- `dict` with `message`/`traceback` or `null`

**Docs match:** Docs now show `list | null` for `nems`/`flatness_kpi` with array examples.

---

### 1.4 `POST /v1/tda/search`

| Endpoint | Request source/schema | Success schema | Error schema | Data dependencies | LLM dependency | Source of truth | Tests | Docs match |
|----------|----------------------|----------------|--------------|-------------------|----------------|-----------------|-------|------------|
| `POST /v1/tda/search` | `TdaSearchRequest` (material_id OR features, k) | `TdaSearchResponse` | HTTP 404, 503 (unavailable), 500 | `tda_local_api.TDALocalSearch`, local model files | None | `backend/app/schemas.py:TdaSearchRequest/Response`, `tda_local_api.py` | `test_integration.py` | Yes |

**Method:** POST (not GET as sometimes assumed)

**Dependencies:** Requires `tda_local_api.py` and trained model artifacts. Returns 503 if unavailable.

---

### 1.5 `GET /v1/materials/{material_id}`

| Endpoint | Request source/schema | Success schema | Error schema | Data dependencies | LLM dependency | Source of truth | Tests | Docs match |
|----------|----------------------|----------------|--------------|-------------------|----------------|-----------------|-------|------------|
| `GET /v1/materials/{material_id}` | Path param `material_id` | `MaterialMetaResponse` | HTTP 404 (not found), 500 (data load error) | `data/stable/tda_6500_materials_with_hidden_sc.csv`, `pymatgen` (optional) | None | `backend/app/crud.py:get_material_meta`, `backend/app/schemas.py:MaterialMetaResponse` | `test_integration.py`, `test_crud.py` | Yes |

**Sublattice field:** Returns `sublattice_element` = first element in pymatgen `Composition.elements` canonical order (or regex fallback). Documented as **deterministic composition label**, NOT physical sublattice.

---

## 2. Discrepancy Analysis

| # | Discrepancy | Severity | Resolution | Future Prompt |
|---|-------------|----------|------------|---------------|
| 1 | `nems`/`flatness_kpi`: `schemas.py` = `list\|None`, `pipeline.py` returns list, **old docs** said `dict\|null` | **P1** (client integration) | **Already fixed** in docs -- now `list \| null` with array examples | -- (done) |
| 2 | `ChatResponse.usage`: was `dict[str,int]`, now `Usage` model with `source` field | **P1** (semantic correctness) | **Already fixed** -- `Usage` model with `source` in {provider, estimated, unavailable} | -- (done) |
| 3 | LiteRT config: hardcoded `qwen3-0.6b-kem-tda.litertlm` in `engine.py`, no `KEM_PROFILE` | **P0** (model load) | **Already fixed** -- `resolve_litertlm_path()` with priority chain, `KEM_PROFILE`, `KEM_LITERTLM_*` in config | -- (done) |
| 4 | Blanket typing: `TdaPipelineResponse` has `dict\|list\|None` fields | **P2** (type hygiene) | Partially addressed -- stable fields (`specVersion`, `material_id`) typed; variable fields (`nems`, `flatness_kpi`, `quantum_bundle`, `errors`) kept as `dict\|list\|None` with docstrings | 14B (refine) |
| 5 | `crud.py::_extract_sublattice_element`: uses `Composition.elements[0]` without documented rule | **P1** (semantic ambiguity) | **Already fixed** -- `SUBLATTICE_SELECTION_METHOD="composition_first_element"`, added `extract_sublattice_info()` with metadata, docstring clarifies "composition label, NOT physical sublattice" | -- (done) |

---

## 3. Severity Classification

| Severity | Criteria | Count |
|----------|----------|-------|
| **P0** | Corrupts scientific result, API crashes, lies about model load | 0 (all fixed) |
| **P1** | Breaks client integration, wrong semantics | 2 (both fixed) |
| **P2** | Docs/type hygiene, technical debt | 1 (blanket typing -- partially addressed) |

---

## 4. Fixed Order of Remediation (from Master Plan)

1. **API docs/schema consistency** -- `nems`/`flatness_kpi` to `list|null` in docs (DONE)
2. **Usage accounting** -- `Usage` model with `source`, Anthropic mapping, fallback zeros (DONE)
3. **LiteRT fallback** -- idempotent load, `_load_failed` guard, `status()` method (DONE)
4. **Model resolver/config** -- `resolve_litertlm_path()`, `KEM_PROFILE`, `KEM_LITERTLM_*` env vars (DONE)
5. **Profile routing** -- `ChatRequest.profile`, 422 for unknown, `model_profile`/`model_status` in response (DONE)
6. **Typed schemas** -- refine blanket unions where stable (PARTIAL -- 14B)
7. **Chemistry selection semantics** -- `SUBLATTICE_SELECTION_METHOD`, `extract_sublattice_info()` (DONE)

---

## 5. Verified Facts

| Fact | Confirmed By |
|------|--------------|
| `run_full_pipeline` returns `list` for `nems`/`flatness_kpi` | `pipeline.py:169-170` |
| `TdaPipelineResponse` expects `list[dict]\|None` | `schemas.py:31,36` |
| Docs now show `list\|null` with array examples | `docs/backend_api.md:179-180,194-195` |
| `Usage` model has `source` field | `models.py:32-52` |
| Anthropic maps `input_tokens` to `prompt_tokens` | `engine.py:323-324` |
| Fallback returns `source="unavailable"` with zeros | `engine.py:47-54, 427-434` |
| `resolve_litertlm_path()` has priority chain | `engine.py:86-111` |
| `KEM_PROFILE` in config with default `tda` | `config.py:48` |
| `ChatRequest.profile` with 422 for unknown | `chat.py:30-38` |
| `SUBLATTICE_SELECTION_METHOD` documented | `crud.py:42,45-52` |
| `extract_sublattice_info()` returns metadata | `crud.py:74-101` |

---

## 6. Open Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| Blanket `dict\|list\|None` in `TdaPipelineResponse` -- may allow invalid shapes at runtime | Medium | Add per-field Pydantic models in 14B if structure stabilizes |
| `TdaSearchResponse` uses `list[Any]` for `closest_materials` | Low | Define `ClosestMaterial` model when search API stabilizes |
| `HealthResponse.litert_lm` is `bool|null` but engine has 3 modes (loaded/unavailable/disabled) | Low | Consider enum or string status in future version |
| `quantum_bundle` structure varies by backend | Medium | Document expected keys per backend version |

---

**Report Path:** `raw/api_contract_audit.md`
**Status:** All critical discrepancies resolved; remaining items are P2 hygiene.
