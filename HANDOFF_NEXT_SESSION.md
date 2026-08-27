# Handoff — Next Session

**Project:** 2D_flat_DeCo — KEM/TDA Materials Lab
**Date:** 2026-08-27
**Status:** Release-ready for the implemented scope

> Этот handoff обновлён после финального acceptance-аудита. Локальный `AGENTS.md`
> принят как проектная инструкция и подарок автора, но намеренно не изменялся.

---

## Итог текущей работы

- Добавлен validated `AtomicStructure` loader для 2dmatpedia-style JSONL.
- Добавлен periodic minimum-image distance и direct atomic TDA через ripser.
- Добавлен CLI режим `lab run-tda --atomic-structure`.
- Синхронизированы pipeline, Phase C и API contract docs с реальными схемами.
- Исправлен CLI: error envelope от `run_full_pipeline()` теперь даёт `rc=4` и не создаёт output.
- Добавлены regression-тесты atomic TDA.

## Ошибки и решения

| Ошибка | Решение |
|---|---|
| Старая API-документация описывала `tda_features` как dict/list без точного типа | Приведена к `TdaFeatureItem[]`, `NemsScoreItem[]`, `FlatnessKpiItem[]` и реальному примеру |
| Phase C docs называли `candidateChronoHotspots` массивом | Исправлено на текущий integer score |
| CLI писал успешный JSON при `errors` внутри pipeline envelope | Добавлена явная проверка `result["errors"]`, `rc=4`, файл не пишется |
| Pre-commit сначала не проходил из-за недоступного `ruff` в shell | Исправлен формат вручную; финальный pre-commit прошёл |
| `git index.lock` временно блокировал commit | Lock исчез, commit повторён успешно |
| `tda_6500_pivot.csv` отсутствует в checkout | Migration не выдумывалась, gap оставлен deferred |

## Проверки

- Полный suite: **132 passed, 1 skipped, 1 xfailed**.
- HTTP integration + schemas: **25 passed**.
- Pipeline CLI acceptance: `pipeline_acceptance=ok`.
- Atomic CLI acceptance: `atomic_acceptance=ok`, `materials_lab.tda.atomic.v0`, `ripser_cpu_atomic`.
- Malformed atomic JSON: `rc=4`.
- Missing material: `rc=4`, output отсутствует.
- Последние commits: `86a986b`, `6495a3c`, `7a7531f`, `8526389`.

## Остаточные ограничения

- LiteRT-LM: нужен cloud GPU для настоящего `.litertlm`; macOS wheel отсутствует.
- Pake Windows/Linux не проверяется на текущей машине.
- Cache migration ждёт отсутствующий `tda_6500_pivot.csv`.
- `AGENTS.md` untracked и не относится к коду текущей работы, не включать автоматически в commit.

---

## Следующий шаг

Если проект финализируется, ничего обязательного не осталось в реализованном scope. Следующие работы только внешние или отдельные P1/P2: Python 3.12 environment, real LiteRT model, Pake cross-platform, cache migration, latency benchmark.

---

## What Works ✅

| Component | Status | How to Verify |
|-----------|--------|---------------|
| TDA Pipeline (single-material) | ✅ | `python -m pytest tests/test_pipeline_critical_fix.py -v` |
| NEMS Stable Normalization | ✅ | `python -m pytest tests/test_nems_normalization.py -v` |
| Backend API (all endpoints) | ✅ | `python -m pytest backend/tests/ -q` (86 passed) |
| LiteRT Model Resolver | ✅ | `python -m pytest backend/tests/test_model_resolver.py -v` |
| KEM Profile Routing | ✅ | `python -m pytest backend/tests/test_profile_routing.py -v` |
| TDA Explainability | ✅ | `python -m pytest backend/tests/test_tda_explain.py -v` |
| CLI (`--material-id`, chat, serve) | ✅ | `python materials_lab_cli.py lab run-tda --material-id 2dm-3 --output /tmp/test.json` |
| Docker Build | ✅ | `docker compose -f docker-compose.yml build backend` |
| Pre-commit | ✅ | `pre-commit run --all-files` |
| Chronon TDA Research | ✅ | `python -m pytest experiments/chronon_tda/tests/ -v` (22 passed) |
| README (badges, mermaid, tables) | ✅ | `git push origin main` |
| CI/CD (GitHub Actions) | ✅ | `.github/workflows/ci.yml` |
| Fine-tune deduplication | ✅ | `scripts/validate_finetune_dataset.py` (110/110 clean) |
| Python 3.12 CI matrix | ✅ | CI runs 3.12 + 3.13 |

---

## What Doesn't Work ❌

| Issue | Severity | Workaround |
|-------|----------|------------|
| Python 3.13 + `ripser` segfault | P0 | Use Python 3.12 venv for TDA compute |
| `litert-lm` no macOS wheel | P0 | Auto-fallback to GGUF/Anthropic (tested) |
| Python 3.12 venv not created locally | P0 | CI uses 3.12; local requires sudo — see `docs/ENV_SETUP.md` |

---

## Exact Commands

### Run All Tests
```bash
# Root tests (TDA pipeline, NEMS)
cd /Users/kovganovaekaterirna/2D_flat_DeCo
.venv/bin/python -m pytest tests/ -q

# Backend API tests
cd /Users/kovganovaekaterirna/2D_flat_DeCo/backend
../.venv/bin/python -m pytest tests/ -q

# Chronon TDA research
cd /Users/kovganovaekaterirna/2D_flat_DeCo
.venv/bin/python -m pytest experiments/chronon_tda/tests/ -v
```

### Run CLI
```bash
# TDA pipeline for material
cd /Users/kovganovaekaterirna/2D_flat_DeCo
.venv/bin/python materials_lab_cli.py lab run-tda --material-id 2dm-3 --output /tmp/tda_out.json

# Chat (fallback mode)
.venv/bin/python materials_lab_cli.py lab chat --prompt "Explain H1 persistence"

# Serve API
.venv/bin/python materials_lab_cli.py lab serve --port 8000
```

### Docker
```bash
cd /Users/kovganovaekaterirna/2D_flat_DeCo
cp .env.example .env
# Edit .env with model paths if needed
docker compose up --build -d
curl http://localhost:8000/v1/health
docker compose logs -f backend
```

---

## Files NOT to Touch Without Backup

| File | Reason |
|------|--------|
| `unda_kem_materials_lab/pipeline.py` | Core TDA pipeline, single-material logic |
| `unda_kem_materials_lab/nems/scores.py` | Stable normalization, NEMS computation |
| `unda_kem_materials_lab/tda/backend.py` | Backend resolution, cache path |
| `backend/app/engine.py` | LiteRT resolver, fallback chain, Anthropic integration |
| `backend/app/schemas.py` | API contracts (nems/kpi = list) |
| `backend/app/api/v1/tda.py` | TDA pipeline endpoint |
| `backend/app/api/v1/chat.py` | Profile routing, usage accounting |
| `backend/app/api/v1/explain.py` | Explainability endpoint |
| `backend/app/services/tda_explainer.py` | Fact packet, fallback explanation |
| `backend/app/crud.py` | Sublattice rule, material metadata |
| `data/kem_tda_instructions_all.jsonl` | Fine-tune dataset (110 examples, deduplicated) |
| `data/tda_6500/tda_6500_pivot.csv` | TDA cache (5,928 rows) |

---

## First 3 Tasks for Next Session

1. **P0: Create Python 3.12 venv locally** — Follow `docs/ENV_SETUP.md`, run `ripser` smoke test (requires sudo or `brew install python@3.12`)
2. **P1: Benchmark GGUF chat latency** — Measure p50/p95 latency with `gemma3_tda_model_q4_k_m.gguf` on macOS
3. **P1: Expand material dataset** — Ingest additional 2D materials beyond `2dm-1`, `2dm-3`

---

## Key Documents to Read

| Document | Purpose |
|----------|---------|
| `docs/ENV_SETUP.md` | Python 3.12 setup, venv commands, test commands |
| `docs/dependency_matrix.md` | Platform constraints, version pins |
| `docs/DOCKER.md` | Docker build, run, model mounting |
| `docs/backend_api.md` | Current API contracts |
| `docs/tda_cache_migration.md` | SQLite adapter design |
| `docs/chronon_tda_research_protocol.md` | Research module protocol |
| `raw/full_regression_report.md` | Complete test results (151 passing) |
| `raw/final_architecture_review.md` | P0/P1 findings |

---

*Generated by Kilo — 2D_flat_DeCo session handoff*
