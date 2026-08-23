# Changelog

**Project:** 2D_flat_DeCo — KEM/TDA Materials Lab
**Format:** Keep a Changelog (https://keepachangelog.com/)

---

## [Unreleased] — 2026-08-23

### Added
- **TDA Pipeline**: Single-material mode (`compute_all=False` default) in `run_full_pipeline()` — NEMS/KPI computed only for target material
- **NEMS Stable Normalization**: `assume_s_flat_scaled_01=True` (default), `global_s_flat_min/max` for fixed-range, legacy min-max opt-in
- **Cache Migration Design**: SQLite adapter with CSV fallback (`docs/tda_cache_migration.md`), opt-in migration CLI
- **Ingestion Integrity Report**: CSV validation for `data/tda_6500/tda_6500_pivot.csv` (5,928 rows, 28 scalar columns)
- **API Contract Audit**: Documented endpoints, request/response schemas, discrepancies (`raw/api_contract_audit.md`)
- **Usage Token Accounting**: `Usage` model with `source` (provider/estimated/unavailable), Anthropic mapping, fallback zeros
- **LiteRT Model Resolver**: `resolve_litertlm_path()` with priority: explicit → base → project root; profiles tda/chrono/ethics
- **KEM Profile Routing**: `ChatRequest.profile` field, `model_profile`/`model_status` in response, 422 for unknown
- **TDA Explainability**: `POST /v1/tda/explain` endpoint, fact packet → LLM / deterministic fallback (`tda_explainer.py`)
- **Sublattice Element Rule**: `SUBLATTICE_SELECTION_METHOD="composition_first_element"`, documented as composition label not physical sublattice
- **Integration API Tests**: `backend/tests/test_integration.py` covering all endpoints
- **Docker Packaging**: Multi-stage `backend/Dockerfile`, `docker-compose.yml`, `.dockerignore`, `docs/DOCKER.md`
- **Environment Setup Guide**: `docs/ENV_SETUP.md` with Python 3.12 instructions, venv creation, test commands
- **Dependency Matrix**: `docs/dependency_matrix.md` with platform constraints (ripser 3.13, litert-lm macOS)
- **Pre-commit Config**: ruff (lint+format), mypy (manual), basic hygiene hooks
- **CI/CD Pipeline**: GitHub Actions (`ci.yml`) with Python 3.12/3.13 matrix, lint, Docker build, dependabot
- **Chronon TDA Research Module**: `experiments/chronon_tda/` with synthetic benchmarks, null models, permutation tests
- **Fine-tune Readiness**: Dataset validation report, validator script, data contract (`docs/finetune_data_contract.md`)
- **README Overhaul**: Badges, mermaid architecture/pipeline/routing diagrams, CLI reference table, research outputs table

### Changed
- **API Schemas**: `nems`/`flatness_kpi` → `list[dict]\|null` (was `dict\|null` in docs)
- **Backend Config**: Added `KEM_PROFILE`, `KEM_LITERTLM_ENABLED`, `KEM_LITERTLM_BASE`, `KEM_GGUF_PATH`, `GGUF_ENABLED`
- **Engine**: Idempotent loading, structured failure states, Anthropic primary with LiteRT/GGUF fallback
- **CLI**: `--material-id` primary for `lab run-tda`, `--input` deprecated alias with warning
- **CLI Templates**: Moved HTML/JS to `backend/templates/` (`chat.html`, `chat_gguf.html`)
- **Pre-commit**: Switched from flake8/black/isort to ruff (lint+format), mypy manual-only
- **Dependencies**: Pinned versions in `requirements.txt` and `backend/pyproject.toml`

### Fixed
- **Pipeline**: Single-material no longer computes NEMS/KPI for full dataset (was O(N) bottleneck)
- **Cache Path**: `TDA_PIVOT_CACHE_PATH` env var, project-root-relative default, no cwd dependency
- **Backend Validation**: Early `ValueError` for unknown TDA backend, `ripser` alias support
- **Usage Tokens**: No more fake `prompt_tokens == completion_tokens`; `source` field documents origin
- **Sublattice**: Removed physical interpretation claim, added `extract_sublattice_info()` with metadata
- **Chat Endpoint**: Unknown profile → 422 (was silent fallback to `tda`)
- **Engine Type Hints**: `_generate_anthropic`/`_generate_gguf` return type corrected to `tuple[str, dict]`
- **Geometry Constants**: Extracted magic numbers in `tda/geometry.py` to named module-level constants
- **Validator Regex**: Refined material ID leakage pattern in `validate_finetune_dataset.py` for better hyphen handling

### Tests
- **Added**: 7 new backend test files (model_resolver, profile_routing, sublattice, tda_explain, usage, integration)
- **Added**: 12 NEMS normalization tests (stability, boundaries, NaN/None/inf, reproducibility)
- **Added**: 5 pipeline critical fix tests (single material, global mode, precomputed, unknown ID, CLI)
- **Added**: 22 chronon_tda tests (signals, embedding, persistence, statistics)
- **All**: 151 tests pass (86 backend + 43 root + 22 chronon_tda)

### Known Limitations
- Python 3.13 + `ripser` = segfault (use Python 3.12 for TDA compute)
- `litert-lm` no macOS wheel (auto-fallback to GGUF/Anthropic)
- Fine-tune dataset: 110 examples, deduplicated (was 123 with 13 duplicates)
- Python 3.12 venv requires sudo locally; CI uses 3.12 (`docs/ENV_SETUP.md`)

---

## [0.1.0] — Baseline (pre-swarm)

### Added
- TDA pipeline with ripser_cpu, placeholder backends
- NEMS placeholder scoring, flatness KPI stub
- FastAPI backend with chat, TDA pipeline, materials endpoints
- CLI with `lab run-tda`, `lab chat`, `lab serve`
- Basic test suite

---

*Generated by Kilo — 2D_flat_DeCo changelog*
