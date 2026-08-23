# Dependency Matrix & Platform Constraints

**Project:** 2D_flat_DeCo — KEM/TDA Materials Lab
**Last updated:** 2026-08-23

---

## 1. Runtime Dependencies (Core)

| Package | Version (pinned) | Source | Purpose | Platform Notes |
|---------|------------------|--------|---------|----------------|
| `numpy` | `==2.5.1` | requirements.txt | Numerical computing | Universal wheel |
| `pandas` | `==2.3.3` | requirements.txt | DataFrames, CSV I/O | Universal wheel |
| `scikit-learn` | `==1.9.0` | requirements.txt | ML utilities | Universal wheel |
| `joblib` | `>=1.4.0` | requirements.txt | Parallel / caching | Universal wheel |
| `ripser` | `==0.6.15` | requirements.txt | Persistent homology (C++) | **No Python 3.13 wheel** — segfaults; use 3.12 |
| `fastapi` | `==0.139.2` | requirements.txt | Web API | Universal wheel |
| `uvicorn` | `==0.51.0` | requirements.txt | ASGI server | Universal wheel |
| `pydantic` | `==2.13.4` | requirements.txt | Validation, settings | Universal wheel |
| `pydantic-settings` | `==2.14.2` | requirements.txt | Settings management | Universal wheel |

---

## 2. TDA Lab Dependencies (Root)

| Package | Version (pinned) | Source | Purpose | Platform Notes |
|---------|------------------|--------|---------|----------------|
| `chemparse` | `==0.3.2` | requirements.txt | Chemical formula parsing | Universal wheel |
| `pymatgen` | `==2026.5.4` | requirements.txt | Materials informatics | Heavy; Fortran ext; optional for sublattice |
| `pymatgen-core` | `==2026.5.18` | requirements.txt | Core pymatgen | Sub-dep |
| `matminer` | `==0.10.1` | requirements.txt | Materials ML features | Heavy; many deps |
| `hdbscan` | `==0.8.44` | requirements.txt | Clustering | Universal wheel |
| `matplotlib` | `==3.11.0` | requirements.txt | Plotting | Universal wheel |
| `ete3` | `==3.1.3` | requirements.txt | Tree viz | Universal wheel |

---

## 3. Backend Dependencies (from `backend/pyproject.toml`)

| Package | Version Spec | Type | Purpose |
|---------|--------------|------|---------|
| `fastapi` | `>=0.109.0` | runtime | Web API |
| `uvicorn[standard]` | `>=0.27.0` | runtime | ASGI server |
| `pydantic` | `>=2.6.0` | runtime | Validation |
| `pydantic-settings` | `>=2.1.0` | runtime | Settings |
| `pandas` | `>=2.1.0` | runtime | Data I/O |
| `python-dotenv` | `>=1.0.0` | runtime | .env loading |
| `ripser` | `>=0.6.5` | runtime | TDA backend |
| `joblib` | `>=1.4.0` | runtime | Caching |
| `scikit-learn` | `>=1.4.0` | runtime | ML utils |

### Optional Dependencies (extras)

| Extra | Packages | Purpose |
|-------|----------|---------|
| `dev` | `pytest>=7.4.0`, `pytest-cov>=4.1.0`, `httpx>=0.26.0`, `black>=24.0.0`, `isort>=5.13.0`, `flake8>=7.0.0`, `mypy>=1.8.0`, `pre-commit>=3.6.0` | Development tooling |
| `runtime` | `pymatgen>=2024.0.0`, `litert-lm>=0.1.0` | Heavy optional runtime |
| `export` | `litert-torch-nightly` | Model export (Colab/GPU) |

---

## 4. Platform-Specific Constraints

| Dependency | Platform Issue | Resolution |
|------------|----------------|------------|
| `ripser` | **No Python 3.13 wheel**; segfaults on 3.13 | Pin Python **3.12** for TDA compute; document in ENV_SETUP.md |
| `litert-lm` | **No macOS PyPI wheel** (Linux/GPU only) | Mark optional; backend auto-falls back to GGUF (llama.cpp) or Anthropic API |
| `pymatgen` | Heavy (Fortran, many deps); slow install | Keep in `runtime` extra; not required for API tests |
| `matminer` | Very heavy; pulls many ML libs | Not in backend; only in root requirements.txt |
| `litert-torch-nightly` | Nightly; GPU/Colab only | `export` extra only; not for local dev |

---

## 5. Version Compatibility Matrix

| Python | ripser | numpy | pandas | pydantic | fastapi | Status |
|--------|--------|-------|--------|----------|---------|--------|
| 3.11 | YES 0.6.x | YES | YES | YES 2.x | YES | Legacy |
| **3.12** | **YES 0.6.15** | YES 2.x | YES 2.x | YES 2.13+ | YES 0.139+ | **Recommended** |
| 3.13 | NO segfault | YES 2.x | YES 2.x | YES 2.13+ | YES 0.139+ | **Do not use for TDA** |

---

## 6. Lock File Strategy

| Environment | Lock File | How to Generate |
|-------------|-----------|-----------------|
| Root TDA Lab | `requirements.txt` (pinned) | Manual curation; `pip freeze > requirements-lock.txt` |
| Backend | `backend/pyproject.toml` + `uv.lock` (if using uv) | `uv lock` or `pip-compile` |

> **Recommendation:** Adopt `uv` for reproducible locks:
> ```bash
> pip install uv
> cd backend && uv lock
> cd .. && uv lock
> ```

---

## 7. Pre-commit Configuration

See `.pre-commit-config.yaml` in repo root.

Hooks configured:
- `ruff` — fast linting (replaces flake8 + isort)
- `black` — formatting
- `mypy` — type checking (optional, can be slow)
- `check-yaml`, `end-of-file-fixer`, `trailing-whitespace` — hygiene

---

## 8. CI Recommendations

```yaml
# .github/workflows/ci.yml (suggested)
jobs:
  test-py312:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install uv
      - run: uv sync --all-extras
      - run: uv run pytest tests/ backend/tests/ -q

  test-py313-api-only:
    runs-on: macos-latest  # or ubuntu
    steps:
      - uses: actions/setup-python@v5
        with:
          python-version: "3.13"
      - run: pip install -e ./backend[dev]
      - run: pytest backend/tests/ -q  # No TDA compute
```

---

*Generated by Kilo — 2D_flat_DeCo dependency audit*
