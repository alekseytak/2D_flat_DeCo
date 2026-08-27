# KEM/TDA Materials Lab — API Contract (v0.1.0)

> Generated from `backend/app/schemas.py`, `backend/app/models.py` and the
> `backend/app/api/v1/*` routers. API version: **0.1.0** (see `APP_VERSION` in
> `backend/app/core/config.py`). All request/response bodies are JSON.

## Conventions
- Base URL (local): `http://localhost:8000`
- All timestamps/ids are server-generated.
- TDA payloads carry an explicit `specVersion` field (`materials_lab.tda.v0`)
  so consumers can detect contract drift.
- Errors use standard HTTP status codes; unexpected server errors return
  `{"detail": "...", "error": "..."}`.

---

## 1. `GET /health`

Liveness/readiness probe. No auth, no body.

### Response `200 OK` — `HealthResponse`
| Field | Type | Notes |
|-------|------|-------|
| `status` | string | always `"ok"` when serving |
| `app_name` | string | e.g. `KEM/TDA Materials Lab API` |
| `app_version` | string | API version (`0.1.0`) |
| `tda_pipeline` | bool | TDA pipeline availability |
| `litert_lm` | bool? | LiteRT-LM runtime available (null if unknown) |
| `gguf` | bool? | local GGUF (llama.cpp) model available (null if unknown) |

```json
{ "status": "ok", "app_name": "KEM/TDA Materials Lab API",
  "app_version": "0.1.0", "tda_pipeline": true, "litert_lm": false, "gguf": true }
```

---

## 2. `POST /v1/chat/completions`

OpenAI-compatible chat completion. Inference backend priority:
Anthropic API → LiteRT-LM → local GGUF (llama.cpp) → static fallback.

### Request — `ChatRequest`
| Field | Type | Default | Constraints |
|-------|------|---------|-------------|
| `model` | string? | null | model id (informational) |
| `messages` | `ChatMessage[]` | — | required; each `{role, content}` |
| `temperature` | float | 0.7 | 0.0 – 2.0 |
| `max_tokens` | int | 256 | 1 – 4096 |
| `stream` | bool | false | streaming not implemented server-side |

### Response `200 OK` — `ChatResponse`
| Field | Type | Notes |
|-------|------|-------|
| `id` | string | `chatcmpl-<hex>` |
| `object` | string | `"chat.completion"` |
| `choices` | `ChatChoice[]` | single choice (`index: 0`) |
| `choices[].message` | `ChatMessage` | `{role:"assistant", content}` |
| `choices[].finish_reason` | string | e.g. `"stop"` |
| `usage` | object | `{prompt_tokens, completion_tokens, total_tokens}` |

```json
{ "id": "chatcmpl-abc123", "object": "chat.completion",
  "choices": [{"index": 0,
    "message": {"role": "assistant", "content": "..."},
    "finish_reason": "stop"}],
  "usage": {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20} }
```

---

## 3. `POST /v1/tda/pipeline`

Run the full TDA pipeline for one material
(`run_full_pipeline`: TDA → NEMS → flatness KPI → quantum bundle).

### Request — `TdaPipelineRequest`
| Field | Type | Default | Notes |
|-------|------|---------|-------|
| `material_id` | string | — | required |
| `geometry_mode` | string | `"montecarlo"` | `simple` / `montecarlo` / `ulam` |
| `n_points` | int | 256 | sample-point count |
| `backend` | string | `"ripser_cpu"` | `ripser_cpu` / `ripser_gpu` / `placeholder` |
| `max_radius` | float | 1.0 | persistence-diagram max radius |
| `max_dimension` | int | 2 | max homology dimension |

### Response `200 OK` — `TdaPipelineResponse`
| Field | Type | Notes |
|-------|------|-------|
| `specVersion` | string | `materials_lab.tda.v0` |
| `material_id` | string | |
| `geometry_mode` | string | mode actually used |
| `n_points` | int | |
| `backend` | string | backend actually used |
| `tda_features` | `TdaFeatureItem[]?` | persistence pairs, Betti profile and stable-hole features |
| `nems` | `NemsScoreItem[]?` | NEMS output |
| `flatness_kpi` | `FlatnessKpiItem[]?` | flatness KPI metrics |
| `quantum_bundle` | dict? | quantum-bundle payload |
| `errors` | dict? | error details if any |

### Errors
- `404` — material not found (`KeyError` / `"not found"` in `errors.message`)
- `500` — pipeline failure (e.g. TDA backend selected but `ripser` not installed)

```json
{ "specVersion": "materials_lab.tda.v0", "material_id": "2dm-1",
  "geometry_mode": "montecarlo", "n_points": 256, "backend": "ripser_cpu",
  "tda_features": [{"specVersion": "materials_lab.tda.v0", "backend": "ripser_cpu",
    "max_radius": 1.0, "max_dimension": 2, "pointsCount": 256,
    "betti0": 1, "betti1": 0, "betti2": 0, "persistencePairs": [],
    "bettiProfile": {}, "stableHoleFeatures": {}, "material_id": "2dm-1"}],
  "nems": [], "flatness_kpi": [],
  "quantum_bundle": {}, "errors": null }
```

---

## 4. `POST /v1/tda/search`

Similarity / classification search over the material dataset
(`TDALocalSearch`: k-NN in scaled feature space on 30 canonical features).

### Request — `TdaSearchRequest`
| Field | Type | Default | Notes |
|-------|------|---------|-------|
| `material_id` | string? | null | lookup by id |
| `features` | `dict[str,float]`? | null | similarity by feature vector |
| `k` | int | 5 | neighbours to return |

### Response `200 OK` — `TdaSearchResponse`
| Field | Type | Notes |
|-------|------|-------|
| `material_id` | string? | |
| `binary_flat_prob` | float? | P(binary flat) |
| `flatness_estimate` | float? | estimated flatness |
| `space_group` | string? | |
| `sublattice` | string? | |
| `hidden_sc_candidate` | int? | hidden-superconductor flag |
| `hidden_sc_note` | string? | |
| `closest_materials` | list? | top-k nearest |
| `model_version` | string? | |

### Errors
- `503` — TDA search engine unavailable (`tda_local_api` not importable)
- `404` — material id not found

```json
{ "material_id": "2dm-1", "binary_flat_prob": 0.9, "flatness_estimate": 0.99,
  "space_group": "P1", "sublattice": "C", "hidden_sc_candidate": 0,
  "hidden_sc_note": null, "closest_materials": ["2dm-2", "2dm-7"], "model_version": "v1" }
```

---

## 5. `GET /v1/materials/{material_id}`

Material metadata lookup (from the stable dataset CSV).

### Path params
- `material_id` (string, required)

### Response `200 OK` — `MaterialMetaResponse`
| Field | Type | Notes |
|-------|------|-------|
| `material_id` | string | |
| `space_group` | string? | |
| `sublattice_element` | string? | |
| `flatness_score` | float? | |
| `binary_flat` | bool? | |
| `hidden_sc_candidate` | int? | |
| `hidden_sc_note` | string? | |

### Errors
- `404` — material not found

```json
{ "material_id": "2dm-1", "space_group": "164", "sublattice_element": "C",
  "flatness_score": 0.5, "binary_flat": true, "hidden_sc_candidate": 0,
  "hidden_sc_note": null }
```

---

## Versioning policy
- Bump `APP_VERSION` in `backend/app/core/config.py` on any breaking change.
- TDA payloads bump the `specVersion` literal (`materials_lab.tda.v0` → `.v1`).
- Chat endpoint mirrors the OpenAI `chat.completion` object shape for client
  compatibility; changing `object`/`choices[].message` is a breaking change.
