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
    "total_tokens": 52
  }
}
```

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
| `tda_features` | `dict \| null` | Topological data analysis features |
| `nems` | `dict \| null` | NEMs output |
| `flatness_kpi` | `dict \| null` | Flatness KPI metrics (Phase C stub — hash-based deterministic approximation, NOT a physical model) |
| `quantum_bundle` | `dict \| null` | Quantum bundle data |
| `errors` | `dict \| null` | Error details if any |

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
| `sublattice_element` | `str \| null` | Sublattice element |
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
