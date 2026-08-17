# 2D_flat_DeCo — Unda / KEM Materials Lab

Topological-data-analysis (TDA) pipeline and FastAPI service for predicting
flat bands in 2D materials, with an on-device chat assistant (LiteRT-LM /
llama.cpp GGUF fallback).

## What it does

- **TDA pipeline** (`unda_kem_materials_lab/`) — computes persistent-homology
  (Betti) profiles from material structures using `ripser`, then derives NEMS,
  flatness KPIs and a "quantum bundle" payload. Contract: `run_full_pipeline()`.
- **FastAPI backend** (`backend/`) — REST endpoints for TDA search/pipeline,
  material metadata lookup, and OpenAI-compatible chat completions.
- **Unified CLI** (`materials_lab_cli.py`) — `lab run-tda`, `lab serve`, and
  Phase B/C/D commands that write contract JSON.
- **Chat** — LiteRT-LM when available; otherwise a local GGUF model via
  llama.cpp, otherwise an Anthropic-compatible API, otherwise a static fallback.

## Architecture

```
unda_kem_materials_lab/   TDA core: pipeline.py, tda/backend.py (ripser)
backend/                  FastAPI app (app/, api/v1/, engine.py, schemas.py)
materials_lab_cli.py      Unified CLI entrypoint
scripts/                  Data ingestion, fingerprint, GGUF tooling
tests/                    Pipeline + contract unit tests
backend/tests/            Backend unit + integration tests (pytest)
raw/                      Archived legacy modules (1.–6. originals)
docs/                     API / CLI references, LiteRT-LM runbooks
```

## Quickstart

```bash
# 1. Environment
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt          # core deps (litert-lm optional on macOS)
cd backend && pip install -e . && cd ..   # backend package + dev deps

# 2. Configure secrets (NEVER commit .env — it is gitignored)
cp .env.example .env
#   edit .env and set ANTHROPIC_API_KEY only if you use the API path
#   rotate any key that was ever committed

# 3. Run the pipeline (CLI)
python materials_lab_cli.py lab run-tda --material-id 2dm-1 --geometry-mode montecarlo

# 4. Run the server
uvicorn backend.app.main:app --reload --port 8000
#   or: python materials_lab_cli.py lab serve

# 5. Tests
pytest backend/tests/ -q
pytest tests/ -q
```

## Notes

- **`litert-lm` has no macOS PyPI wheel.** The backend automatically falls back
  to a local GGUF model (`gemma3_tda_model_q4_k_m.gguf`) through llama.cpp, so
  on-device chat works without LiteRT-LM or a paid API key.
- **Large artifacts are gitignored.** Model weights (`*.gguf`, `*.safetensors`,
  `*.litertlm`), virtual envs (`.venv/`), caches (`__pycache__/`), and data
  (`data/`, `raw/`) are excluded from version control. See `.gitignore`.
- **Security:** `.env` contains secrets and must never be committed. Use
  `.env.example` as the template.

## License

MIT — see `LICENSE`.
