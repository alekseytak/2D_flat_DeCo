# 2D_flat_DeCo — Unda / KEM Materials Lab

<p align="left">
  <img src="https://img.shields.io/badge/CI-passing-brightgreen?style=for-the-badge" alt="CI" />
  <img src="https://img.shields.io/badge/license-MIT-blue?style=for-the-badge" alt="License" />
  <img src="https://img.shields.io/badge/python-3.12%20%7C%203.13-yellow?style=for-the-badge" alt="Python" />
  <img src="https://img.shields.io/badge/docker-ready-blue?style=for-the-badge" alt="Docker" />
  <img src="https://img.shields.io/badge/tda-ripser-orange?style=for-the-badge" alt="TDA" />
</p>

Topological-data-analysis (TDA) pipeline and FastAPI service for predicting
flat bands in 2D materials, with an on-device chat assistant (LiteRT-LM /
llama.cpp GGUF fallback).

## What it does

- **TDA pipeline** — computes persistent-homology (Betti) profiles from material
  structures using `ripser`, then derives NEMS, flatness KPIs and a "quantum
  bundle" payload.
- **FastAPI backend** — REST endpoints for TDA search/pipeline, material
  metadata lookup, and OpenAI-compatible chat completions.
- **Unified CLI** — `lab run-tda`, `lab serve`, and Phase B/C/D commands that
  write contract JSON.
- **Chat** — LiteRT-LM when available; otherwise a local GGUF model via
  llama.cpp, otherwise an Anthropic-compatible API, otherwise a static fallback.

---

## Architecture

```mermaid
graph TB
    subgraph "Client Layer"
        CLI[materials_lab_cli.py]
        HTTP[HTTP / OpenAPI Client]
    end

    subgraph "API Layer"
        FASTAPI[FastAPI app<br/>backend/app/main.py]
        V1[v1 routers<br/>chat, explain, pipeline, search]
    end

    subgraph "Core Services"
        TDA[TDA Pipeline<br/>run_full_pipeline]
        NEMS[NEMS Engine]
        KPI[Flatness KPIs]
        ENGINE[Chat Engine<br/>LiteRT / GGUF / Anthropic]
    end

    subgraph "Data & Storage"
        RIPSER[ripser<br/>persistent homology]
        SCHEMAS[Pydantic Schemas<br/>Typed contracts]
        CACHE[(GGUF / LiteRTLM<br/>Model Cache)]
    end

    CLI --> FASTAPI
    HTTP --> FASTAPI
    FASTAPI --> V1
    V1 --> TDA
    V1 --> ENGINE
    TDA --> RIPSER
    TDA --> NEMS
    TDA --> KPI
    ENGINE --> CACHE
    V1 --> SCHEMAS
```

---

## Pipeline Flow

```mermaid
flowchart LR
    A["Material Input<br/>(POSCAR / JSON)"] --> B["Preprocess<br/>symmetry, neighbors"]
    B --> C["ripser<br/>persistence diagram"]
    C --> D["Betti Curves"]
    D --> E["NEMS Score<br/>(geometry-aware)"]
    D --> F["Flatness KPI"]
    E --> G["Quantum Bundle<br/>JSON contract"]
    F --> G
    G --> H["CLI / API<br/>output"]
```

---

## Backend Routing

```mermaid
flowchart TD
    A["Chat Request"] --> B{"LiteRT-LM<br/>available?"}
    B -->|Yes| C["LiteRT-LM<br/>(on-device)"]
    B -->|No| D{"GGUF model<br/>present?"}
    D -->|Yes| E["llama.cpp<br/>GGUF inference"]
    D -->|No| F{"API key<br/>configured?"}
    F -->|Yes| G["Anthropic<br/>API"]
    F -->|No| H["Static<br/>fallback"]
    C --> I["OpenAI-compatible<br/>response"]
    E --> I
    G --> I
    H --> I
```

---

## Project Structure

```
2D_flat_DeCo/
├── unda_kem_materials_lab/   TDA core: pipeline.py, tda/backend.py (ripser)
├── backend/                  FastAPI app (app/, api/v1/, engine.py, schemas.py)
├── materials_lab_cli.py      Unified CLI entrypoint
├── scripts/                  Data ingestion, fingerprint, GGUF tooling
├── tests/                    Pipeline + contract unit tests
├── backend/tests/            Backend unit + integration tests (pytest)
├── experiments/              Research modules (chronon TDA, null models)
├── raw/                      Archived legacy modules
├── docs/                     API / CLI references, runbooks, Docker guide
└── .github/workflows/        CI matrix (Python 3.12 / 3.13, lint, Docker)
```

---

## Quickstart

```bash
# 1. Environment (Python 3.12 recommended)
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt          # core deps (litert-lm optional on macOS)
cd backend && pip install -e . && cd ..  # backend package + dev deps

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
pytest tests/ backend/tests/ experiments/chronon_tda/tests/ -q
```

### Docker

```bash
docker compose up --build
```

See [`docs/DOCKER.md`](docs/DOCKER.md) for production deployment.

---

## CLI Reference

| Command | Description | Example |
|---|---|---|
| `lab run-tda` | Run full TDA pipeline for a material | `python materials_lab_cli.py lab run-tda --material-id 2dm-1` |
| `lab serve` | Start FastAPI server | `python materials_lab_cli.py lab serve --port 8000` |
| `lab chat` | Launch chat REPL | `python materials_lab_cli.py lab chat` |
| `lab chat --server` | Chat via running API | `python materials_lab_cli.py lab chat --server http://localhost:8000` |

See [`docs/CLI_REFERENCE.md`](docs/CLI_REFERENCE.md) for full options.

---

## Research Outputs

| Module | Location | Description |
|---|---|---|
| TDA pipeline | `unda_kem_materials_lab/` | Persistent homology → NEMS + KPIs |
| Chronon TDA | `experiments/chronon_tda/` | Signal embeddings, null models, statistical tests |
| Fine-tune dataset | `data/kem_tda_instructions_all.jsonl` | 110 deduplicated instruction pairs |
| Regression reports | `raw/full_regression_report.md` | 152 tests, pass/fail summary |
| Architecture review | `raw/final_architecture_review.md` | APPROVE with P0/P1 findings |

---

## CI / Quality

| Workflow | Purpose |
|---|---|
| `ci.yml` | Test matrix (Python 3.12 full, 3.13 API-only), lint, Docker build |
| `pre-commit` | `ruff format`, `ruff check`, `mypy` (manual) |
| `dependabot.yml` | Dependency updates |

Tests: **151 passing**
- 86 backend (API, schemas, integration)
- 43 root (TDA pipeline, NEMS, contracts)
- 22 chronon TDA (research)

---

## Notes

- **`litert-lm` has no macOS PyPI wheel.** The backend automatically falls back
  to a local GGUF model through llama.cpp, so on-device chat works without
  LiteRT-LM or a paid API key.
- **Large artifacts are gitignored.** Model weights (`*.gguf`, `*.safetensors`,
  `*.litertlm`), virtual envs (`.venv/`), caches (`__pycache__/`), and data
  (`data/`, `raw/`) are excluded from version control. See `.gitignore`.
- **Security:** `.env` contains secrets and must never be committed. Use
  `.env.example` as the template.

---

## License

MIT — see [`LICENSE`](LICENSE).
