# KEM/TDA Chat API Reference

Base URL: `http://localhost:8000` (default)

## Endpoints

### `GET /health`

Health check. Returns service status and dependency availability.

**Response schema** (`HealthResponse`):

| Field | Type | Description |
|-------|------|-------------|
| `status` | `str` | Always `"ok"` when healthy |
| `tda_pipeline` | `bool` | Whether the TDA pipeline is available |
| `litert_lm` | `bool \| null` | Whether LiteRT-LM runtime is available |

**Example**:

```json
{
  "status": "ok",
  "tda_pipeline": true,
  "litert_lm": false
}
```

> **Note:** `litert_lm` is `false` on macOS because `litert-lm-api` has no macOS wheel on PyPI. On Linux, install with `pip install litert-lm-api` to enable native inference.

---

### `POST /v1/chat/completions`

Chat completions. Falls back to placeholder text if LiteRT-LM is unavailable.

**Request schema** (`ChatRequest`):

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `model` | `str \| null` | `null` | Model identifier (ignored; always uses configured LiteRT-LM model) |
| `messages` | `list[ChatMessage]` | — | Conversation messages |
| `temperature` | `float` | `0.7` | Sampling temperature (0.0–2.0) |
| `max_tokens` | `int` | `256` | Max new tokens (1–4096) |
| `stream` | `bool` | `false` | Streaming support (not yet implemented) |
| `profile` | `str \| null` | `null` | KEM profile selector (`tda` \| `chrono` \| `ethics`). Unknown value → HTTP 422. Defaults to `KEM_PROFILE` (tda). |

**Message schema** (`ChatMessage`):

| Field | Type | Description |
|-------|------|-------------|
| `role` | `str` | `"user"`, `"assistant"`, or `"system"` |
| `content` | `str` | Message text |

**Example request**:

```bash
curl -X POST http://localhost:8000/v1/chat/completions   -H "Content-Type: application/json"   -d '{
    "model": "qwen3-0.6b-kem-tda",
    "messages": [
      {"role": "user", "content": "What is TDA?"}
    ],
    "temperature": 0.7,
    "max_tokens": 256
  }'
```

**Example response** (`ChatResponse`):

```json
{
  "id": "chatcmpl-abc123",
  "object": "chat.completion",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "Topological Data Analysis (TDA)..."
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 10,
    "completion_tokens": 42,
    "total_tokens": 52,
    "source": "provider"
  },
  "model_profile": "tda",
  "model_status": "loaded"
}
```

**Token usage `source` field**

The `usage` object always reports `prompt_tokens`, `completion_tokens`
(`total_tokens` is derived as their sum), plus a `source` field that documents
where the counts came from:

| `source` | Meaning |
|----------|---------|
| `"provider"` | Tokens measured by the LLM provider API (e.g. Anthropic `input_tokens` / `output_tokens`, or llama.cpp usage). |
| `"estimated"` | Computed locally by an explicit, documented method. |
| `"unavailable"` | Tokens were **not** measured; `prompt_tokens`, `completion_tokens`, and `total_tokens` are all `0`. |

When no model is loaded (fallback mode) or the runtime cannot measure tokens,
the API returns `"source": "unavailable"` with all-zero counts — it never
fabricates token numbers.

```json
{
  "usage": {
    "prompt_tokens": 0,
    "completion_tokens": 0,
    "total_tokens": 0,
    "source": "unavailable"
  }
}
```



**Profile routing**

The chat endpoint accepts an optional `profile` field (`tda`, `chrono`,
`ethics`). An unknown profile returns **HTTP 422** with
`detail.valid_profiles` listing the allowed values; the server never
silently substitutes `tda`.

The response includes two transparency fields:

| Field | Meaning |
|-------|---------|
| `model_profile` | The KEM profile used for this request. |
| `model_status` | LLM backend status: `loaded` (local model active), `fallback` (primary path unavailable, fell back), or `unavailable` (no model could be loaded). The API never claims a local model produced the answer when it did not. |

When LiteRT-LM is unavailable, the response contains a fallback message:

```json
{
  "choices": [
    {
      "message": {
        "content": "[fallback] LiteRT-LM is not available. Set KEM_LITERTLM_PATH to a valid .litertlm and install litert-lm."
      }
    }
  ]
}
```

---

### `POST /v1/tda/pipeline`

Run the full TDA analysis pipeline for a material.

**Request schema** (`TdaPipelineRequest`):

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `material_id` | `str` | — | Material identifier |
| `geometry_mode` | `str` | `"montecarlo"` | Geometry generation mode (`simple`, `montecarlo`, `ulam`) |
| `n_points` | `int` | `256` | Number of sample points |
| `backend` | `str` | `"ripser_cpu"` | TDA backend |
| `max_radius` | `float` | `1.0` | Maximum radius for persistence diagram |
| `max_dimension` | `int` | `2` | Maximum homology dimension |

**Response schema** (`TdaPipelineResponse`):

| Field | Type | Description |
|-------|------|-------------|
| `specVersion` | `str` | Schema version |
| `material_id` | `str` | Material identifier |
| `geometry_mode` | `str` | Geometry mode used |
| `n_points` | `int` | Points used |
| `backend` | `str` | TDA backend used |
| `tda_features` | `list \| null` | Topological data analysis features (list of feature dicts; single-material mode yields a one-element list) |
| `nems` | `list \| null` | NEMS output — list of score dicts (keys: `material_id`, `source_db`, `s_flat`, `s_betti`, `s_t2`, `s_kem_decogerenc`, `nems`) |
| `flatness_kpi` | `list \| null` | Flatness KPI metrics (list of KPI dicts; Phase C stub — hash-based deterministic approximation, NOT a physical model) |
| `quantum_bundle` | `dict \| null` | Quantum bundle data |
| `errors` | `dict \| null` | Error details if any — on failure: `{"message": str, "traceback": str}`; `null` on success |

**Example success response** (note: `nems` and `flatness_kpi` are JSON **arrays**):

```json
{
  "specVersion": "materials_lab.tda.v0",
  "material_id": "2dm-3",
  "geometry_mode": "montecarlo",
  "n_points": 256,
  "backend": "ripser_cpu",
  "tda_features": [ { "material_id": "2dm-3", "H0_count": 12, "H1_count": 3 } ],
  "nems": [ { "material_id": "2dm-3", "source_db": "2dmatpedia", "s_flat": 0.84646, "nems": 0.62 } ],
  "flatness_kpi": [ { "structureId": "2dm-3", "flatnessScoreApprox": 0.71, "notes": "hash-based stub" } ],
  "quantum_bundle": { "bundleId": "bundle_1_1_1" },
  "errors": null
}
```

---

### `POST /v1/tda/search`

Search materials by ID or feature vector using TDA local search (RF + KNN).

**Request schema** (`TdaSearchRequest`):

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `material_id` | `str \| null` | `null` | Material ID to classify |
| `features` | `dict[str, float] \| null` | `null` | Feature vector for similarity search |
| `k` | `int` | `5` | Number of nearest neighbors |

**Response schema** (`TdaSearchResponse`):

| Field | Type | Description |
|-------|------|-------------|
| `material_id` | `str \| null` | Material identifier |
| `binary_flat_prob` | `float \| null` | Probability of being binary flat |
| `flatness_estimate` | `float \| null` | Estimated flatness score |
| `space_group` | `str \| null` | Space group identifier |
| `sublattice` | `str \| null` | Sublattice element |
| `hidden_sc_candidate` | `int \| null` | Hidden superconductor flag |
| `hidden_sc_note` | `str \| null` | Hidden SC note |
| `closest_materials` | `list \| null` | Closest matching materials |
| `model_version` | `str \| null` | Model version used |

---

### `GET /v1/materials/{material_id}`

Get metadata for a material by its ID.

**Response schema** (`MaterialMetaResponse`):

| Field | Type | Description |
|-------|------|-------------|
| `material_id` | `str` | Material identifier |
| `space_group` | `str \| null` | Space group |
| `sublattice_element` | `str \| null` | Sublattice element — a **deterministic composition label** (first element in canonical ordering via pymatgen, or regex fallback). This is NOT a proven physical sublattice assignment (see `SUBLATTICE_SELECTION_METHOD`). |
| `flatness_score` | `float \| null` | Flatness score |
| `binary_flat` | `bool \| null` | Whether binary flat |
| `hidden_sc_candidate` | `int \| null` | Hidden SC flag |
| `hidden_sc_note` | `str \| null` | Hidden SC note |

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `KEM_LITERTLM_PATH` | `qwen3-0.6b-kem-tda.litertlm` | Path to the `.litertlm` model file |

---

## LiteRT-LM Availability

The `litert-lm-api` Python package is required for native LiteRT-LM inference. It is available for Linux (`manylinux_2_27_x86_64`, `aarch64`) and Android, but **not macOS**. On macOS, the backend runs in fallback mode.

To enable native inference on Linux:

```bash
pip install litert-lm-api
```

Then set the model path:

```bash
export KEM_LITERTLM_PATH=/path/to/qwen3-0.6b-kem-tda.litertlm
```

### Engine modes

The LiteRT engine reports one of three runtime modes (not a fabricated
"model generated this" status):

| Mode | Condition | `/v1/chat/completions` behavior |
|------|-----------|-------------------------------|
| `loaded` | `KEM_LITERTLM_ENABLED=true`, package importable, model file resolved & present | Local `.litertlm` inference. |
| `unavailable` | package not installed, or model file missing, or load error | Engine falls back transparently; the response is **not** presented as a local-model answer. |
| `disabled` | `KEM_LITERTLM_ENABLED=false` | Engine never attempts to import or load a model. |

The chat endpoint never claims a local model produced the answer when it did
not. Token `usage.source` is `"unavailable"` in fallback/unavailable modes.

### Model path resolution (priority)

1. `KEM_LITERTLM_ENABLED=false` → LiteRT disabled (no import/load).
2. `KEM_LITERTLM_PATH` (explicit) → highest priority, used as-is.
3. `KEM_LITERTLM_BASE`/`<profile-file>` → when a base dir is configured.
4. project-root-relative default → `<project>/<profile-file>`.

Profile → file mapping (default profile `tda`):

| Profile | File |
|---------|------|
| `tda` | `qwen3-0.6b-kem-tda.litertlm` |
| `chrono` | `qwen3-0.6b-kem-chrono.litertlm` |
| `ethics` | `qwen3-0.6b-kem-ethics.litertlm` |

Unknown profiles raise a configuration error — there is **no silent
fallback** to `tda`.
