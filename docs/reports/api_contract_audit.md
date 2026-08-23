# API Contract Audit — `2D_flat_DeCo` backend

**Date:** 2026-08-18
**Scope:** Read-only audit. No source code changed.
**Source of truth hierarchy (agreed):**
1. `run_full_pipeline()` in `unda_kem_materials_lab/pipeline.py` (actual runtime contract)
2. Pydantic schemas in `backend/app/schemas.py` (must validate #1)
3. `docs/backend_api.md` (must match #2)

---

## 1. Endpoint contract table

| Endpoint | Request source / schema | Success schema | Error schema | Data dependencies | LLM dependency | Source of truth | Tests | Docs match |
|---|---|---|---|---|---|---|---|---|
| `GET /v1/health` | — (no body) | `HealthResponse` (`backend/app/schemas.py:56`) | HTTP 500 only if uncaught | `check_dependencies()` imports `litert_lm`, `llama_cpp` | None (only reports availability) | `schemas.py` + `engine.check_dependencies` | `backend/tests/test_main.py` | matches |
| `POST /v1/chat/completions` | `ChatRequest` (`backend/app/models.py:13`) | `ChatResponse` (`models.py:27`); `usage` is `dict[str,int]` | HTTP 500 on `generate_reply` exception | None | **Yes** — `engine.generate_reply` → Anthropic/LiteRT/GGUF/fallback | `engine.py` + `models.py` | `backend/tests/` chat tests | mismatch (usage shape, see D2) |
| `POST /v1/tda/pipeline` | `TdaPipelineRequest` (`schemas.py:6`) | `TdaPipelineResponse` (`schemas.py:15`) | HTTP 404 (not found) / 500 (pipeline error) | `data/stable/tda_6500_materials_with_hidden_sc.csv` via `load_material_embeddings`; TDA cache | None | `pipeline.py` + `schemas.py` | `backend/tests/test_integration.py`, `tests/test_pipeline_critical_fix.py` | mismatch (`nems`/`flatness_kpi` type, see D1) |
| `POST /v1/tda/search` | `TdaSearchRequest` (`schemas.py:28`) | `TdaSearchResponse` (`schemas.py:34`) | HTTP 503 (engine missing) / 404 (unknown id) / 500 | `tda_local_api.TDALocalSearch` (optional, often absent) | None | `tda.py:57` → `tda_local_api` | `backend/tests/` (skipped if import missing) | doc says "GET/POST" but code is **POST only** (`tda.py:57`) |
| `GET /v1/materials/{material_id}` | path param `material_id: str` | `MaterialMetaResponse` (`schemas.py:46`) | HTTP 404 (not found) | `data/stable/tda_6500_materials_with_hidden_sc.csv` via `crud.get_material_meta` | None | `crud.py` + `schemas.py` | `backend/tests/test_crud.py` | matches |

---

## 2. Actual `run_full_pipeline()` response shape (source of truth)

From `unda_kem_materials_lab/pipeline.py:161-172` (success) and `:175-189` (failure):

| Field | Actual runtime type | Schema field type (`schemas.py:15-25`) | Notes |
|---|---|---|---|
| `specVersion` | `str` (`"materials_lab.tda.v0"`) | `str` | ok |
| `material_id` | `str` | `str` | ok |
| `geometry_mode` | `str` | `str` | ok |
| `n_points` | `int` | `int` | ok |
| `backend` | `str` | `str` | ok |
| `tda_features` | **`list`** — `[ {…} ]` (one dict wrapped in a list; see `pipeline.py:109` `tda_items = [tda_features]`, then `:111` `tda_features = tda_items`, then `:167`) | `dict | list | None` | Schema allows both; runtime is **list** |
| `nems` | **`list[dict]`** — `[NEMSScores.asdict()]` | `list | None` | matches `list` |
| `flatness_kpi` | **`list[dict]`** — `[FlatnessKPI dict]` | `list | None` | matches `list` |
| `quantum_bundle` | **`dict`** (from `export_quantum_bundle`) | `dict | None` | ok |
| `errors` | `None` (success) / `dict{message, traceback}` (failure) | `dict | None` | ok |

### Element shape of `nems` item (`NEMSScores.asdict`, `nems/scores.py:61`)
```
{ "material_id": str, "source_db": str, "s_flat": float,
  "s_betti": float, "s_t2": float, "s_kem_decogerenc": float, "nems": float }
```

### Element shape of `flatness_kpi` item (`compute_flatness_kpi_for_structures`, `phase_c/flatness_kpi.py:62-66`)
```
{ "specVersion": str, "structureId": str, "kagomeFlag": bool,
  "flatnessScoreApprox": float, "notes": str }
```

---

## 3. Discrepancy table

| ID | Discrepancy | Severity | Location | Decision (from user) | Future prompt |
|---|---|---|---|---|---|
| **D1** | `docs/backend_api.md:132-133` documents `nems` / `flatness_kpi` as `dict \| null`, but `schemas.py` and `pipeline.py` use **`list`** | **P1** (breaks client integration / wrong semantics) | `docs/backend_api.md:132`, `schemas.py:22-23`, `pipeline.py:168-169` | Keep `list \| None` in schema (matches pipeline). Fix **docs** to `list \| null` + show one element's keys. Do NOT revert pipeline to dict. | 14B |
| **D2** | Chat `usage` fills `prompt_tokens == completion_tokens == tokens_used` even when not measured separately. No `source` field. Fallback returns all-zero but no `source: "unavailable"`. | **P1** (false semantics) | `chat.py:41-45`; `engine.py:218,267,299,315` | Add typed `Usage` model with `source: "provider" \| "estimated" \| "unavailable"`. Anthropic: `input_tokens→prompt_tokens`, `output_tokens→completion_tokens`. Fallback/unavailable: all 0 + `source="unavailable"`. | 15B |
| **D3** | Hardcoded default `.litertlm` filename + no `KEM_PROFILE` / `KEM_LITERTLM_BASE` / `KEM_LITERTLM_ENABLED`. | **P1** (blocks KEM profile routing, non-transparent config) | `engine.py:61` | Remove hardcoded path. Add env priority: `KEM_LITERTLM_ENABLED` → `KEM_LITERTLM_PATH` (explicit) → `KEM_LITERTLM_BASE` + profile filename → project-relative default. Add `KEM_PROFILE` (tda/chrono/ethics, default tda). | 21B |
| **D4** | Blanket union `tda_features: dict \| list \| None`. In practice always `list`. | **P2** (type hygiene) | `schemas.py:21` | Narrow to stable shape only where structure is fixed. For `tda_features` keep `list[dict[str,Any]]` with docstring; do NOT force a strict model while backend output varies. | 14B (typed schemas) |
| **D5** | `_extract_sublattice_element` uses `Composition.elements[0]` with no documented rule; regex fallback silent. | **P2** (implicit physical ambiguity) | `crud.py:38-46` | Document as **composition-first-element** deterministic label (NOT proven sublattice). Add `selection_method` metadata internally. Keep public JSON field name for compatibility. | 15C |
| **D6** | `docs/backend_api.md` search header — verified POST only; no change needed. (Audit initially mis-flagged; code `tda.py:57` POST, docs already POST.) | **P2** (doc already correct) | `tda.py:57`, `docs/backend_api.md:139` | No doc change required. | 14B |
| **D7** | `TdaPipelineResponse.errors` has no fixed shape; pipeline returns `{message, traceback}`. | **P2** | `schemas.py:25`, `pipeline.py:185-188` | Define a single error format `{code, message, detail}`; preserve backward compat with transitional serializer if needed. | 14B |

---

## 4. Confirmed facts (verified in code)

- `TdaPipelineResponse.nems` / `flatness_kpi` → **`list`** is the real contract (`pipeline.py:168-169`, `schemas.py:22-23`). Docs wrong, not the pipeline.
- `tda_features` is returned as a **list** `[{…}]` (`pipeline.py:109` then `:111`, `:167`). Schema `dict | list | None` accepts it; docs should reflect list.
- Chat `usage` currently: `{"prompt_tokens": tokens_used, "completion_tokens": tokens_used, "total_tokens": tokens_used*2}` (`chat.py:41-45`). For Anthropic, `tokens_used = usage.get("output_tokens", max_tokens)` (`engine.py:223`) → so completion is real-ish but prompt is copied equal → **false**.
- Fallback returns `tokens_used=0` (`engine.py:315`) → honest zeros but no `source` marker.
- `engine.py:61`: `LITERTLM_PATH = os.environ.get("KEM_LITERTLM_PATH", "qwen3-0.6b-kem-tda.litertlm")` — filename hardcoded as default, not via `settings`.
- `config.py` has **no** `KEM_PROFILE`, `KEM_LITERTLM_BASE`, `KEM_LITERTLM_ENABLED` (only `KEM_LITERTLM_PATH`, `LITERTLM_ENABLED`, `KEM_GGUF_PATH`).
- `crud._extract_sublattice_element` → `comp.elements[0]` (`crud.py:42`) when pymatgen present; else regex `^([A-Z][a-z]?)` (`crud.py:45`).

---

## 5. Open risks

- **R1 (P1):** A client reading `nems` as a dict (per current docs) will crash on a list. Must fix docs before any client work.
- **R2 (P1):** Chat usage over-states measurement; downstream token accounting/logging is misleading.
- **R3 (P1):** No profile/config separation means KEM council (Prompt 22) cannot be introduced without 21B.
- **R4 (P2):** `tda_features` as `list[dict]` is surprising; consumers may expect a single dict. Document explicitly.
- **R5 (P2):** `sublattice_element` label is chemically ambiguous; must not be presented as a physical sublattice assignment.

---

## 6. Fixed remediation order (agreed)

1. **API docs/schema consistency** (14B) — D1, D4, D6, D7
2. **Usage accounting** (15B) — D2
3. **LiteRT fallback hardening** (already partially present; verify in 21B)
4. **Model resolver / config** (21B) — D3
5. **Profile routing** (Prompt 22) — depends on 21B
6. **Typed schemas** (14B partial) — D4
7. **Chemistry selection semantics** (15C) — D5

---

## 7. Files referenced

- `backend/app/schemas.py` — `TdaPipelineResponse` (15), `TdaSearchResponse` (34), `MaterialMetaResponse` (46), `HealthResponse` (56)
- `backend/app/models.py` — `ChatRequest` (13), `ChatResponse` (27)
- `backend/app/api/v1/tda.py` — `tda_pipeline` (21), `tda_search` (57, POST)
- `backend/app/api/v1/chat.py` — `chat_completions` (17), usage build (41-45)
- `backend/app/api/v1/health.py` — `health` (12)
- `backend/app/api/v1/materials.py` — `get_material` (15)
- `backend/app/engine.py` — `LITERTLM_PATH` (61), `check_dependencies` (45), Anthropic mapping (218-228), fallback (304-315)
- `backend/app/crud.py` — `_extract_sublattice_element` (38-46), `get_material_meta` (49)
- `backend/app/core/config.py` — settings (no KEM_PROFILE)
- `unda_kem_materials_lab/pipeline.py` — `run_full_pipeline` return (161-189)
- `unda_kem_materials_lab/nems/scores.py` — `NEMSScores` (61)
- `unda_kem_materials_lab/phase_c/flatness_kpi.py` — `compute_flatness_kpi_for_structures` return (62-66)
- `docs/backend_api.md` — D1 (132-133), D6 (139)
