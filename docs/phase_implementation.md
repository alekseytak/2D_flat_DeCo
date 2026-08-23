# Phase Implementation Plan (from `docs/project/0_TODO_IMPLEMENTATION.md`)

**Source**: `docs/project/0_TODO_IMPLEMENTATION.md` — implementation tracker for Unda/KEM Materials Lab

---

## Phase A — Minimal Runnable Skeleton ✅ **COMPLETED**

| Task | Status | Deliverable |
|------|--------|-------------|
| A1: Package structure | ✅ | `unda_kem_materials_lab/` with `tda/`, `embeddings/`, `nems/`, `exports/`, `cli/` |
| A2: CLI entrypoint | ✅ | `materials_lab_cli.py` with `lab` subcommand + 9 operations |
| A3: Deterministic TDA stubs | ✅ | `tda/betti.py` — VR complex, persistence diagrams, Betti profiles |

**Validation**: `python -m py_compile` passes, all modules import cleanly.

---

## Phase B — Data IO + Flatness Integration ✅ **COMPLETED**

| Task | Status | Deliverable |
|------|--------|-------------|
| B1: Embeddings IO | ✅ | `embeddings/material_embeddings_io.py` — `load_material_embeddings()` reads `data/stable/tda_6500_materials_with_hidden_sc.csv` |
| B2: NEMS scores | ✅ | `nems/scores.py` — `compute_nems_for_all_materials()` combines `S_flat` + placeholder Betti/KEM |

**Pipeline**: `run_full_pipeline(material_id)` in `pipeline.py` wires all stages.

---

## Phase C — Real TDA/Betti Implementation 🔄 **IN PROGRESS / PARTIAL**

| Task | Status | Notes |
|------|--------|-------|
| C1: Choose TDA backend | ✅ | `ripser_cpu` backend implemented in `tda/backend.py` |
| C2: Core implementations | ✅ | `compute_vr_complex`, `compute_persistence_diagrams`, `compute_betti_profile` in `tda/betti.py` + `tda/backend.py` |
| C3: Smoke test | ✅ | `tests/test_pipeline_critical_fix.py` — synthetic + real material tests |

**Note**: Phase C uses **ripser** via `ripser-cpu` package. The "placeholder" betti.py was replaced with real implementation.

---

## Phase D — NEMS + JSON Exports ✅ **COMPLETED**

| Task | Status | Deliverable |
|------|--------|-------------|
| D1: Stable-hole heuristic | ✅ | `nems/scores.py` — `S_betti` extraction via `extract_stable_hole_features()` |
| D2: Exporters | ✅ | `phase_c/quantum_bundle_export.py` — `export_quantum_bundle()` with schema `materials_lab.quantum-bundle.v0` |

**Contract**:
- `material-score.v0` — NEMS output
- `materials_lab.flatness-kpi.v0` — flatness KPI
- `materials_lab.tda.v0` — TDA features
- `materials_lab.quantum-bundle.v0` — aggregated quantum payload

---

## Phase C+ — ATQEC / Quantum-Bundle Bridge ✅ **NEW (this run)**

| Task | Status | Deliverable |
|------|--------|-------------|
| Bridge module | ✅ | `phase_c/atqec_bridge.py` — `PipelineOutputProcessor`, `QuantumBundleTranslator`, `MetricsValidator` |
| Export wiring | ✅ | `export_quantum_bundle(bridge_payload=...)` parameter |
| Tests | ✅ | `tests/test_atqec_bridge.py` — 24 unit/integration tests |
| Metrics source | ✅ | `docs/task_summary_metrics.md` — AUC=0.960, Acc=0.941, R²=0.471, top Betti features |

**Purpose**: Map real pipeline outputs (TDA betti, NEMS, flatness KPI) → stable quantum payload (`DeCogerencSignature`, `TemporalTransitionMetrics`, `KEMContext`) instead of hard-coded placeholders.

---

## Validation ✅ **ALL PASS**

| Check | Status |
|-------|--------|
| `python -m py_compile` all modules | ✅ |
| CLI smoke tests (`lab run-tda`) | ✅ 5/5 passed |
| Unit tests (backend) | ✅ 33 passed, 2 skipped |
| ATQEC bridge tests | ✅ 24 passed |
| Data contract tests | ✅ 3 passed |
| **Total** | **32 passed** |

---

## Current Gaps (Next Steps)

| Priority | Task | Notes |
|----------|------|-------|
| P1 | `litert-lm` on macOS | No wheel; fallback to GGUF/llama.cpp works; `litert-lm` moved to optional in `requirements.txt` |
| P1 | Pake desktop wrapper | Cross-platform build + test needed |
| P2 | Colab QLoRA → real `.litertlm` | Unblocks LiteRT-LM path |
| P2 | Versioned API contract docs | Generate markdown from `app/schemas.py` |
| P3 | Continuous eval pipeline | Batch eval + continuous monitoring for chat endpoint |

---

## Stale Raw Docs (do not promote)

These files in `raw/` are superseded and should **not** be promoted to `docs/`:

| File | Reason |
|------|--------|
| `docs/project/EXACT_FILE_PATHS.md` | Obsolete file listing |
| `docs/project/REPO_STRUCTURE_FOR_LLM.md` | Superseded by `REPO_MAP.md` |
| `docs/project/MINI_AGENT_TASK_TYPES.md` | Internal agent config |
| `raw/Dockerfile` | Superseded by `backend/Dockerfile` + `docker-compose.yml` |
| `raw/UNDaKEMMaterialsLab_TODO.md` | Superseded by `TODO.md` |
| `raw/tasks.yaml` | Internal task tracking |

---

## Reference Reports (in `raw/` — keep for history)

| File | Content |
|------|---------|
| `docs/project/TASK_SUMMARY.md` | Full Phase B–D metrics (AUC 0.960, etc.) |
| `raw/tda_6500_classification.md` | Classification details |
| `raw/tda_h2_voids_analysis.md` | H₂ analysis |
| `raw/tda_embedding_vs_geometry.md` | Embedding PH vs synthetic |
| `raw/sg127_case_study.md` | Space Group 127 deep dive |
