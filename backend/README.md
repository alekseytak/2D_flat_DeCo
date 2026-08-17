# KEM/TDA Chat API

FastAPI-powered backend for the Unda/KEM Materials Lab. Provides REST endpoints for TDA pipeline execution, material search, and LiteRT-LM powered chat completions.

## Development

```bash
cd backend
# Install in editable mode (from repo root)
pip install -e backend/
# Or with uv
uv sync --backend

# Run the server
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Or use the CLI from the repo root:

```bash
python materials_lab_cli.py lab serve --host 0.0.0.0 --port 8000
```

## Running Tests

```bash
cd backend
pytest tests/ -v
```

Tests mock `TDALocalSearch` to avoid loading the 606 MB model artifact.

## Environment

| Variable | Description | Default |
|----------|-------------|---------|
| `KEM_LITERTLM_PATH` | Path to `.litertlm` model file | `qwen3-0.6b-kem-tda.litertlm` |

- `KEM_LITERTLM_PATH` must be set for on-device LiteRT-LM inference. Without it, the chat endpoint falls back to a placeholder response.

## Endpoints

### Health
- `GET /health` — Service health check with dependency availability

### Chat
- `POST /v1/chat/completions` — Chat completions (LiteRT-LM or fallback)

### TDA Pipeline
- `POST /v1/tda/pipeline` — Run full TDA analysis pipeline for a material
  - Body: `TdaPipelineRequest` (material_id, geometry_mode, n_points, backend, max_radius, max_dimension)
  - Returns: `TdaPipelineResponse` with specVersion, tda_features, nems, flatness_kpi (Phase C stub — hash-based deterministic approximation), quantum_bundle
- `POST /v1/tda/search` — Search materials by ID or feature vector (KNN/RF)
- `GET /v1/materials/{material_id}` — Get material metadata

## API Docs
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Architecture

```
backend/
├── app/
│   ├── main.py           # FastAPI app: routes, middleware, lifespan, error handler
│   ├── schemas.py        # Pydantic V2 request/response models
│   ├── crud.py           # Read-only CSV/joblib data access
│   ├── engine.py         # LiteRT-LM inference engine with fallback
│   └── models.py         # Pydantic V2 chat models (ChatRequest, ChatResponse, etc.)
├── tests/
│   ├── __init__.py
│   └── test_main.py      # 5 tests (health, pipeline, search, material, chat)
├── conftest.py            # Test path setup (adds project root to sys.path)
├── pyproject.toml        # Package config (kem-chat-backend)
└── README.md             # This file
```

## Key Design Decisions

- **No database** — read-only CSV/joblib for CRUD
- **Python 3.11+** target
- **Pydantic V2** for all models
- **`from __future__ import annotations`** throughout
- **LiteRT-LM** for on-device inference with graceful fallback
- **GPU backend** abstracted in `tda/backend.py` (CPU only for now)
- **Cache** in `tda/backend.py` for TDA results (file-based CSV)
