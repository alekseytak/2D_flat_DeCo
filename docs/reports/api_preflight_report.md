# API preflight report

Дата: 2026-08-18
Рабочий корень: `/Users/kovganovaekaterirna/2D_flat_DeCo`
Роль: integrator

## Environment и команды

Проверки выполнены без функциональной переработки и без удаления `.bak`:

- `git status --short`
- `git diff --check`
- `git diff --stat`
- `git ls-files` для `.env`, `.litertlm`, `.gguf`, `.bak`, cache и секретных артефактов
- `git grep` для API/HF токенов и абсолютных путей
- `backend/.venv/bin/python -m pytest -q backend/tests` (repeat: 87 passed, 1 skipped, 1 xfailed)
- TestClient smoke с `PYTHONPATH="$PWD:$PWD/backend" backend/.venv/bin/python ...`
- TestClient `/openapi.json` schema inspection: `TdaPipelineResponse` exposes `tda_features`, `nems`, `flatness_kpi` as nullable arrays of objects; `Usage` exposes derived `total_tokens` and `source`
- проверка `resolve_litertlm_path()` для disabled, `tda`, `chrono`, unknown
- `cmp` и `git diff --no-index` для двух `.bak`

Примечание: `./backend/.venv/bin/pytest` отсутствует как launcher. Рабочий эквивалент через Python-модуль выполнен успешно.

## API smoke matrix

| Endpoint / case | Result | Observed behavior |
|---|---:|---|
| `GET /health` | PASS, 200 | `status=ok`, `tda_pipeline=true`, `litert_lm=false`, `gguf=false`; secrets and paths absent in JSON |
| chat without profile | PASS, 200 | fallback; usage all zero, `source=unavailable`, `model_profile=tda`, `model_status=unavailable` |
| chat `profile=tda` | PASS, 200 | same transparent fallback contract |
| chat `profile=chrono` | PASS, 200 | profile preserved, no silent substitution |
| chat unknown profile | PASS, 422 | `invalid_profile`, valid profiles `chrono`, `ethics`, `tda` |
| `POST /v1/tda/pipeline`, `2dm-1` | BLOCKED, 500 | default `ripser_cpu` selected but `ripser` is not installed in the active environment |
| `POST /v1/tda/explain`, `2dm-1` | BLOCKED, 500 | same missing `ripser` dependency prevents fact packet creation |
| `POST /v1/tda/search`, known ID | BLOCKED, 503 | `tda_local_api.py` is not available in the active import path |
| `POST /v1/tda/search`, unknown ID | BLOCKED, 503 | search engine unavailable before ID lookup |
| `GET /v1/materials/2dm-1` | PASS, 200 | material metadata returned; `sublattice_element` is a composition label via regex fallback |
| `GET /openapi.json` | PASS, 200 | All six requested public paths are registered; pipeline 200 references `TdaPipelineResponse`; chat documents 422 response |
| `POST /v1/tda/pipeline`, unknown material | PASS, 404 | Unknown embedding material is rejected as not found |
| `POST /v1/tda/explain`, unknown material | MISMATCH, 500 | Same unknown material produces 500 instead of the pipeline's 404 |
| `POST /v1/tda/search`, empty body | BLOCKED, 503 | Dependency failure is reported before request-shape validation |

The initial API attempt failed only because the project root was absent from `PYTHONPATH`; it was rerun with the correct project and backend roots. No source change was needed.

## LiteRT configuration matrix

| Configuration | Result |
|---|---|
| `KEM_LITERTLM_ENABLED=false` | `resolve_litertlm_path()` raises the explicit disabled `RuntimeError`; engine status does not attempt a model load |
| enabled, profile `tda`, no model file | resolves `qwen3-0.6b-kem-tda.litertlm`; actual macOS runtime unavailable because `litert_lm` is not installed |
| enabled, profile `chrono`, no model file | resolves `qwen3-0.6b-kem-chrono.litertlm` |
| unknown profile | explicit `ValueError`, allowed profiles listed; no silent `tda` fallback |
| repeated load attempt | `_load_attempted` prevents repeated model loading attempts |

The chat API reports fallback/unavailable honestly and reports zero token usage with `source=unavailable`.

## Documentation: match / mismatch

### Matches

- `.env.example` contains `KEM_PROFILE`, `KEM_LITERTLM_ENABLED`, `KEM_LITERTLM_PATH`, and `KEM_LITERTLM_BASE`; values contain no real secret and no absolute local path.
- `docs/backend_api.md` documents profile routing, 422 for unknown profiles, usage source semantics, array contracts, fallback behavior, and the composition-label limitation for `sublattice_element`.
- `docs/tda_explainability.md` documents fact-packet-first explainability and the four semantic sections.
- Pydantic schemas define `tda_features`, `nems`, and `flatness_kpi` as lists.

### Mismatches / confirmed risks

1. `docs/cli_reference.md` does not document the new KEM profile settings. This is documentation drift, not a runtime failure.
2. `/v1/tda/pipeline` and `/v1/tda/explain` cannot be acceptance-tested with their default `ripser_cpu` backend because `ripser` is missing. The permitted `backend=placeholder` path was tested and separately fails with a list/dict response-contract mismatch documented below.
3. `/v1/tda/search` cannot be acceptance-tested because `tda_local_api.py` exists but import fails with `ModuleNotFoundError: No module named 'joblib'`. The earlier 503 message says the file is not found, which is less precise than the actual dependency failure.
4. The permitted `backend=placeholder` public pipeline path also fails: `run_full_pipeline()` returns `tda_features` as a dict in the placeholder branch, while `TdaPipelineResponse` requires a list. This produces a Pydantic validation error and HTTP 500. This is a confirmed contract mismatch, not merely an environment limitation.
5. `backend/app/core/config.py` still contains an absolute user path as the default `KEM_GGUF_PATH`. This violates portable configuration hygiene and is a confirmed blocker for clean packaging. It was not changed because the instruction forbade functional changes during preflight.
6. The JSON keys emitted by explainability are lowercase (`measured`, `derived`, `interpretation`, `limitations`), while the task names the conceptual sections with initial capitals. The existing docs and tests use lowercase JSON keys. Treat this as consistent with the current API contract, not a defect to change during preflight.
7. `GET /health` reports dependency availability, while detailed fallback status is exposed by chat response. This is honest but less granular than a full engine-status contract.
8. `POST /v1/tda/explain` returns HTTP 500 for an unknown material while `POST /v1/tda/pipeline` returns 404 for the same material. This is an observable error-contract inconsistency.
9. `POST /v1/tda/search` returns 503 for an empty request because dependency import failure happens before request-shape validation. This is acceptable as an unavailable-service response but prevents normal 422 validation while the dependency is absent.

## `.bak` inventory and recommendations

### `unda_kem_materials_lab/nems/scores.py.bak`

- Not identical to the working file.
- The working file is newer and contains `_safe_float`, which handles `None`, non-numeric, NaN and infinity safely before normalization.
- The `.bak` contains no unique code absent from the working file.
- Recommendation: `delete after approval`.

### `unda_kem_materials_lab/phase_c/quantum_bundle_export.py.bak`

- Not identical to the working file.
- The working file is newer and contains `bridge_payload` support and safe quantum payload merging.
- The `.bak` contains no unique code absent from the working file.
- Recommendation: `delete after approval`.

No `.bak` imports or references were found in the repository scan. The files were not deleted.

## Git hygiene

- `git diff --check`: PASS.
- Working tree contains the pre-existing chain of modified/untracked files, including the two `.bak` files. No commit or cleanup was performed.
- No tracked `.env`, `.litertlm`, `.gguf`, or `.bak` files were found by `git ls-files`.
- No API key or HF token pattern was found in the scanned tracked source/config files.
- Absolute user paths are present in `backend/app/core/config.py` and legacy/raw scripts and reports. The config default is the relevant portability blocker.
- Large data/model artifacts exist in the repository workspace, but the tracked-sensitive-candidate scan did not identify them as tracked `.gguf`, `.litertlm`, or cache paths.

## Verdict

# BLOCKED

## Completion follow-up

Минимальные исправления выполнены после исходного preflight:

- установлены runtime `ripser`, `joblib`, `scikit-learn` в активный backend venv;
- добавлены `ripser`, `joblib`, `scikit-learn` в `backend/pyproject.toml`, `joblib` в `requirements.txt`;
- placeholder pipeline теперь возвращает `tda_features` как список, согласованный с OpenAPI;
- explain для неизвестного material теперь возвращает `404`, как pipeline;
- `KEM_GGUF_PATH` переведён на portable project-relative default с сохранением абсолютного env override;
- восстановлены локальные search artifacts из стабильных datasets: `rf_combined_v1.joblib`, `scaler_v1.joblib`, `knn_combined_v1.joblib`;
- search response сохраняет `material_id`, пустой search body возвращает `422`;
- CLI reference дополнен новыми KEM/GGUF параметрами.

Acceptance follow-up:

- `POST /v1/tda/pipeline` с `backend=placeholder`: `200`, `tda_features` имеет тип `list`;
- `POST /v1/tda/explain` для неизвестного material: `404`;
- `POST /v1/tda/search` для `2dm-1`: `200`, response содержит `material_id=2dm-1`;
- пустой `POST /v1/tda/search`: `422`;
- backend suite: `87 passed, 1 skipped, 1 xfailed`, 494 warnings;
- `git diff --check`: чисто.

Остаётся BLOCKED только исходный production-readiness verdict: полноценный real-model acceptance не подтверждён для восстановленной RF-модели, потому что исходный `rf_combined_v1.joblib` отсутствовал и был локально пересоздан из доступных стабильных CSV. Артефакты игнорируются git и не коммитятся. Бесплатное независимое ревью было запущено двумя free-моделями, но обе попытки завершились provider endpoint failure до выдачи review, поэтому их выводы не использованы как evidence.

The profile/fallback/chat/material contracts are preflight-ready, and 87 backend tests pass with 1 skipped and 1 expected failure. The complete API wave is not ready because the real pipeline and explain endpoints return 500 without `ripser`, search returns 503 without `tda_local_api.py`, and the backend config contains an absolute user path.

## Follow-up prompt

`[ROLE: integrator][VERBS: configure, install, serve, probe, smoke, verify, document]\n\nIn /Users/kovganovaekaterirna/2D_flat_DeCo, do not redesign the API. Make the smallest environment/packaging fixes needed for preflight:\n1. Make ripser available in the backend test/runtime environment, or explicitly configure the documented placeholder backend for a deterministic smoke run.\n2. Make tda_local_api importable from the backend process without changing the public response contract.\n3. Replace the absolute default KEM_GGUF_PATH with a portable project-relative resolution while preserving env override precedence.\n4. Re-run the real TestClient matrix for pipeline, explain, search and materials.\n5. Do not delete either .bak until explicit approval.\n6. Report exact files changed and test output.`

Only after these blockers are resolved should the verdict be changed to `READY_FOR_NEXT_WAVE`.
