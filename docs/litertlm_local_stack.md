# LiteRT-LM local stack

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -U fastapi uvicorn pydantic
```

### LiteRT-LM Python API (Linux only)

The `litert-lm-api` package provides the `litert_lm.Engine` Python API for native inference. It is **not available on macOS** (no macOS wheel on PyPI).

```bash
# Linux only
pip install litert-lm-api
```

### macOS fallback

On macOS, the backend runs in fallback mode. The `/health` endpoint shows `litert_lm: false`, and `/v1/chat/completions` returns a placeholder message.

To use LiteRT-LM on macOS, run the backend on a Linux machine or use a Colab-hosted inference server.

## Model

The default model is `qwen3-0.6b-kem-tda.litertlm` (Qwen3-0.6B, TorchAO mixed INT4, ~475 MiB).

Place it in the project root, or set a custom path:

```bash
export KEM_LITERTLM_PATH=/path/to/your/model.litertlm
```

The model file must have the `LITERTLM` magic header (first 8 bytes). Validate with:

```bash
xxd qwen3-0.6b-kem-tda.litertlm | head -1
# Should show: 4c49 5445 5254 4c4d ...
```

## Colab artifacts

- Notebook: `raw/qwen3_0.6b_kem_tda_litertlm_colab.ipynb`
- Expected output: `qwen3-0.6b-kem-tda.litertlm`

## Run backend

```bash
cd backend
uvicorn app.main:app --reload
```

Or use the CLI from the repo root:

```bash
python materials_lab_cli.py lab serve --host 0.0.0.0 --port 8000
```

## Run Pake wrapper

Prerequisites: `pnpm install -g pake-cli`

```bash
bash scripts/build_pake.sh
```

## API

- `GET /health` — service health and dependency check
- `POST /v1/chat/completions` — chat completions (LiteRT-LM or fallback)
- `POST /v1/tda/pipeline` — run TDA analysis pipeline
- `POST /v1/tda/search` — search materials by ID or features
- `GET /v1/materials/{material_id}` — get material metadata

## CLI chat

The `lab chat` command supports two backends:

| Backend | Description |
|---------|-------------|
| `gguf` (default) | llama-cpp-python with a GGUF model |
| `litertlm` | LiteRT-LM via FastAPI backend |

```bash
# GGUF mode (default)
python materials_lab_cli.py lab chat --model gemma3_tda_model_q4_k_m.gguf --prompt "Explain TDA"

# LiteRT-LM mode
python materials_lab_cli.py lab chat --backend litertlm --prompt "Explain TDA"
```

## Docs

- [API Reference](backend_api.md) — full endpoint documentation
- [CLI Reference](cli_reference.md) — all commands and options
- [LiteRT-LM Parallel Plan](litertlm_parallel_plan.md) — architecture and execution plan
- [LiteRT-LM Roadmap](litertlm_roadmap.md) — migration plan and milestones
