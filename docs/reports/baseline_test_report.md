# Baseline Test Report — 2D_flat_DeCo

**Generated**: 2026-08-17
**Scope**: Read-only. No code modified.

---

## Environment

| Item | Value |
|------|-------|
| Python | 3.13.7 |
| venv | `.venv` |
| fastapi | 0.139.2 |
| pydantic | 2.13.4 |
| pymatgen | 2026.5.4 |
| ripser | 0.6.15 |
| numpy | 2.5.1 |
| scipy | 1.18.0 |
| litert-lm | 0.14.0 (CLI tool, not Python module) |
| llama-cpp-python | **NOT installed** |

---

## Smoke Tests

| Script | Result | Notes |
|--------|--------|-------|
| `raw/run_smoke_phase_b.py` | ✅ PASS | CLI validation + TDA contract |
| `raw/run_smoke_phase_c.py` | ✅ PASS | Negative + happy-path stub export |
| `raw/run_smoke_phase_d.py` | ✅ PASS | Geometry modes (simple/montecarlo/ulam) |
| `raw/run_smoke_ripser_synthetic.py` | ✅ PASS (3/3) | Circle, Betti profile, ripser vs placeholder |
| `raw/run_smoke_cli_chat.py` | ⚠️ SKIP | `llama-cpp-python` not installed |

---

## Unit Tests

| Suite | Passed | Failed | Skipped | XFailed |
|-------|--------|--------|---------|---------|
| `tests/test_atqec_bridge.py` | 24 | 0 | 0 | 0 |
| `tests/test_data_contracts.py` | 3 | 0 | 0 | 0 |
| `tests/test_pipeline_critical_fix.py` | 5 | 0 | 0 | 0 |
| `backend/tests/test_config.py` | 5 | 0 | 0 | 0 |
| `backend/tests/test_crud.py` | 7 | 0 | 1 | 0 |
| `backend/tests/test_main.py` | 12 | 0 | 0 | 1 |
| `backend/tests/test_schemas.py` | 10 | 0 | 0 | 0 |
| `backend/tests/test_integration.py` | 8 | 0 | 0 | 0 |
| **Total** | **74** | **0** | **1** | **1** |

---

## Failure Classification

| Issue | Classification | Impact |
|-------|---------------|--------|
| `litert_lm` module not importable | **Expected** — `litert-lm` is a CLI tool, not a Python library | Backend uses GGUF/llama.cpp fallback |
| `llama-cpp-python` not installed | **Missing dependency** — optional, for live chat server | Chat smoke skipped, not a code defect |
| `backend/tests/test_crud.py` skipped | **Expected** — test marked `@pytest.mark.skip` | No action needed |
| `backend/tests/test_main.py` xfailed | **Expected** — test marked `@pytest.mark.xfail` | Known limitation, not a regression |

---

## What's Needed to Make Tests Reproducible

1. Install `llama-cpp-python` for full chat smoke test
2. Create `backend/.venv_py312` for Python 3.12 compatibility
3. No data/model changes needed — all tests pass on current state
