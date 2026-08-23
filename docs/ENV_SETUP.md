# Environment Setup Guide

**Project:** 2D_flat_DeCo — KEM/TDA Materials Lab
**Last updated:** 2026-08-23

---

## 1. Recommended Python Version

| Component | Python Version | Status |
|-----------|----------------|--------|
| **TDA pipeline / `ripser`** | **3.12.x** | Required (3.13 segfaults with `ripser`) |
| **Backend API (FastAPI)** | 3.11+ | Works on 3.12, 3.13 |
| **CLI / smoke scripts** | 3.11+ | Works on 3.12, 3.13 |

> **Known blocker:** Python 3.13 causes segfaults in `ripser` (C++ extension). Use **Python 3.12** for any TDA computation.

---

## 2. Creating Virtual Environments

### Backend (Python 3.12 — recommended)

```bash
# Install Python 3.12 (macOS)
brew install python@3.12

# Create isolated venv for backend
/opt/homebrew/bin/python3.12 -m venv backend/.venv_py312

# Activate
source backend/.venv_py312/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install backend dependencies
pip install -e ./backend[dev]

# Verify
python -c "import ripser; print('ripser OK')"
python -c "import fastapi; print('fastapi OK')"
pytest backend/tests/ -q
```

### Root / TDA Lab (Python 3.12 — recommended)

```bash
# Create isolated venv for root/TDA lab
/opt/homebrew/bin/python3.12 -m venv .venv_py312

# Activate
source .venv_py312/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install TDA lab dependencies
pip install -r requirements.txt

# Optional: install pymatgen for sublattice extraction
pip install pymatgen

# Verify
python -c "from unda_kem_materials_lab.pipeline import run_full_pipeline; print('pipeline OK')"
pytest tests/ -q
```

### Current Working Environments (Python 3.13 — fallback only)

| Environment | Path | Python | Use Case |
|-------------|------|--------|----------|
| Root venv | `.venv` | 3.13 | API tests only (no TDA compute) |
| Backend venv | `backend/.venv` | 3.13 | API tests only (no TDA compute) |

> **Do not use 3.13 venvs for TDA computation** — `ripser` will segfault.

---

## 3. Dependency Installation Commands

### Backend (from `backend/pyproject.toml`)

```bash
# Core runtime
pip install -e ./backend

# With dev tools (pytest, black, isort, flake8, mypy, pre-commit)
pip install -e ./backend[dev]

# With optional heavy deps (pymatgen, litert-lm)
pip install -e ./backend[runtime]

# All together
pip install -e ./backend[dev,runtime]
```

### Root / TDA Lab (from `requirements.txt`)

```bash
# Core TDA dependencies
pip install -r requirements.txt

# For sublattice extraction (optional)
pip install pymatgen
```

---

## 4. Version Verification Commands

```bash
# Check Python version
python --version

# Check key packages
python -c "
import sys
print('Python:', sys.version.split()[0])
import ripser; print('ripser:', ripser.__version__)
import fastapi; print('fastapi:', fastapi.__version__)
import pydantic; print('pydantic:', pydantic.__version__)
import numpy; print('numpy:', numpy.__version__)
import pandas; print('pandas:', pandas.__version__)
import sklearn; print('sklearn:', sklearn.__version__)
try:
    import pymatgen; print('pymatgen:', pymatgen.__version__)
except: print('pymatgen: not installed')
try:
    import litert_lm; print('litert_lm: available')
except: print('litert_lm: not available (expected on macOS)')
"
```

---

## 5. Test Commands

### Backend tests (run in `backend/.venv_py312`)

```bash
cd /Users/kovganovaekaterirna/2D_flat_DeCo/backend
../.venv_py312/bin/python -m pytest tests/ -q
```

### Root / TDA tests (run in `.venv_py312`)

```bash
cd /Users/kovganovaekaterirna/2D_flat_DeCo
.venv_py312/bin/python -m pytest tests/ -q
```

### Smoke scripts (require TDA venv)

```bash
# Phase B (NEMS + S_flat)
.venv_py312/bin/python raw/run_smoke_phase_b.py

# Phase C (flatness KPI)
.venv_py312/bin/python raw/run_smoke_phase_c.py

# Phase D (quantum bundle)
.venv_py312/bin/python raw/run_smoke_phase_d.py

# Ripser synthetic
.venv_py312/bin/python raw/run_smoke_ripser_synthetic.py
```

---

## 6. Known Limitations

| Issue | Workaround |
|-------|------------|
| **Python 3.13 + `ripser` = segfault** | Use Python 3.12 venv for TDA compute |
| **`litert-lm` no macOS wheel** | Backend auto-falls back to GGUF (llama.cpp) or Anthropic API; LiteRT not required for dev |
| **`pymatgen` heavy install** | Optional; only needed for `sublattice_element` extraction |
| **Homebrew Python 3.12 install hangs on macOS 12** | Download installer from python.org or use `pyenv install 3.12.14` |

---

## 7. Environment Variables (`.env`)

Copy `.env.example` to `.env` and adjust:

```bash
cp .env.example .env
# Edit .env for your paths / API keys
```

Key variables for TDA:
- `TDA_PIVOT_CACHE_PATH` — path to cache CSV (default: `data/stable/tda_6500_pivot.csv`)
- `KEM_PROFILE` — `tda` | `chrono` | `ethics` (default: `tda`)
- `KEM_LITERTLM_ENABLED` — `true`/`false` (default: `true`)
- `KEM_LITERTLM_PATH` — explicit `.litertlm` path (highest priority)
- `KEM_LITERTLM_BASE` — base dir for profile models
- `KEM_GGUF_PATH` — path to GGUF model for llama.cpp fallback

---

## 8. Quick Start (one-liner for CI)

```bash
# Assumes Python 3.12 is on PATH as python3.12
python3.12 -m venv .venv_py312 && source .venv_py312/bin/activate && pip install -U pip && pip install -r requirements.txt && pip install -e ./backend[dev] && pytest tests/ backend/tests/ -q
```

---

## 9. Troubleshooting

### `ripser` import fails
```bash
# Ensure Python 3.12
python --version  # must be 3.12.x
pip install --force-reinstall ripser==0.6.15
```

### `pymatgen` install fails
```bash
# May need system deps
brew install gcc  # for fortran extensions
pip install pymatgen
```

### Tests hang / segfault
```bash
# You're likely on Python 3.13
# Switch to .venv_py312
deactivate
source .venv_py312/bin/activate
pytest tests/ -q
```

---

*Generated by Kilo — 2D_flat_DeCo environment setup*
