# Repository Structure for LLM Agent — 2D Materials + TDA + KEM/QEM

**Root**: `/Users/kovganovaekaterirna/2D_flat_DeCo/`  
**Last updated**: 2026-07-18  
**Purpose**: Map all key texts for fine-tuning Gemma-270M on 2D materials + TDA + KEM/QEM

---

## 1. Core 2D Materials + TDA Papers (Primary Training Corpus)

| # | File Path | Description | Size |
|---|-----------|-------------|------|
| 1 | `документы/2d материалы ( не мое) .pdf` | **2d-materialy-ne-moe.pdf** — Core 2D materials review (external) | 2.3 MB |
| 2 | `документы/Топология материалы ( не мое) .pdf` | **Topologiia-materialy-ne-moe.pdf** — Topology in materials science (external) | 6.6 MB |
| 3 | `TASK_SUMMARY.md` | **Master TDA summary** — All 4 tasks, metrics, artifacts, conclusions | 8.4 KB |
| 4 | `data/tda_6500/classification/tda_6500_flatness_classification.md` | Task 1 full report — 6500 dataset, AUC 0.96, RF vs LogReg | 4.5 KB |
| 5 | `data/tda_6500/h2_analysis/TASK_2_H2_ANALYSIS_REPORT.md` | Task 2 — H₂ voids analysis, 98.9% presence, no flatness signal | — |
| 6 | `data/tda_6500/embedding_ph/TASK_3_EMBEDDING_PH_REPORT.md` | Task 3 — t-SNE/UMAP/PCA + PH, real vs synthetic comparison | — |
| 7 | `data/tda_6500/sg127_analysis/TASK_4_SG127_REPORT.md` | Task 4 — SG 127 deep dive, selection bias in 244 subset | — |

---

## 2. Handoff & Task Tracking

| # | File Path | Description |
|---|-----------|-------------|
| 1 | `handoff.md` | **Complete project handoff** — Phases A–D, Local Search Engine, artifacts, next steps |
| 2 | `TASK_SUMMARY.md` | Consolidated task summary with metrics, artifacts, conclusions |
| 3 | `TODO.md` | Current task checklist (Phase D ✅, Local Search ✅, next steps) |
| 4 | `UNDaKEMMaterialsLab_TODO.md` | Legacy Phase D TODO (now done) |

---

## 3. KEM/QEM Core Documents (Base Theory)

| # | File Path | Description |
|---|-----------|-------------|
| 1 | `документы/Схема КЭМ от и до 2.md` | **Skhema-KEM-ot-i-do-2.md** — KEM end-to-end schema v2 |
| 2 | `документы/KEM-4.2-manifesto-md.md` | **KEM-4.2-manifesto-md.md** — KEM 4.2 manifesto |
| 3 | `документы/👾KЭM:QEM ( пространство время) Spacetime Limit Specification v0.1.md` | **KEM-QEM-prostranstvo-vremia-Spacetime-Limit-Specification-v0.1.md** — Spacetime limit spec |
| 4 | `документы/⭕️DeCogerenc_Full_Analysis_Report_2025.pdf` | **Vnutrennii-Audit-Dokumentov-Fizicheskogo-Konsiliuma.pdf** — DeCogerenc full analysis |
| 5 | `Materials–Chrono–KEM-Stack-Primer-v0.1.md` | Stack primer: Materials → TDA → Flatness KPI → Quantum Bundle → KEM/QEM/ATQEC |
| 6 | `документы/🧩Т КЭМ и симметрия Temporal-Reversibility-v0.2.md` | Temporal reversibility spec v0.2 |
| 7 | `документы/🧩Т КЭМ и симметрия Temporal-Reversibility-v0.1.md` | Temporal reversibility spec v0.1 |
| 8 | `документы/TemporalTransitionMetrics-v1.0.0-and-mapping.md` | Temporal transition metrics v1.0 |
| 9 | `документы/KEM-4x-theory-and-model.md` | KEM 4x theory & model |
| 10 | `документы/KEM_4x_Data_Contracts_Draft_0_1.md` | KEM 4x data contracts draft |
| 11 | `документы/kem-4x-architecture-readme.md` | KEM 4x architecture readme |
| 12 | `документы/KEM-4.4-Quantum-Harmonic-Edition-RU` | KEM 4.4 Quantum Harmonic Edition (RU) |
| 11 | `документы/ATQEC-2.0.md` | ATQEC 2.0 specification |
| 12 | `документы/ATQEC-2.0-QFI-plateaus.md` | ATQEC 2.0 QFI plateaus |
| 13 | `документы/ATQEC-Filters-and-Code.md` | ATQEC Filters and Code |
| 14 | `документы/QuantumTemporal-Governance-ru.md` | Quantum temporal governance (RU) |
| 15 | `документы/Simulation-First-Protocol-ru.md` | Simulation-first protocol (RU) |
| 15 | `документы/qem-ethical-agent-annex.md` | QEM ethical agent annex |
| 16 | `документы/qem-semantic-geometric-memory-layer-rfc.md` | QEM semantic geometric memory layer RFC |
| 17 | `документы/DeCogerenc-to-KEM-Integration.md.md` | DeCogerenc to KEM integration |
| 18 | `документы/KEM-4x-theory-and-model.md` | KEM 4x theory and model |
| 19 | `документы/KEM_4x_Data_Contracts_Draft_0_1.md` | KEM 4x data contracts draft |
| 20 | `Materials–Chrono–KEM-Stack-Primer-v0.1.md` | Full stack primer (materials → KEM/QEM) |

---

## 4. DeCogerenc / ATQEC / Temporal Documents

| # | File Path | Description |
|---|-----------|-------------|
| 1 | `документы/⭕️DeCogerenc_Full_Analysis_Report_2025.pdf` | DeCogerenc full analysis report 2025 |
| 2 | `документы/💢DeCogerenc_Research_Plan_2025.md` | DeCogerenc research plan 2025 |
| 3 | `документы/Истории 📗 Space of Histories and DeCogerenc.md` | Space of histories and DeCogerenc |
| 3 | `документы/Декогеренция atqec_magic_system.py` | ATQEC magic system code |
| 4 | `документы/Декогеренция general_config.yaml` | ATQEC general config |
| 4 | `документы/ATQEC-2.0.md` | ATQEC 2.0 spec |
| 5 | `документы/ATQEC-2.0-QFI-plateaus.md` | ATQEC 2.0 QFI plateaus |
| 5 | `документы/ATQEC-Filters-and-Code.md` | ATQEC filters and code |
| 6 | `документы/ATQEC-QFI-colab тесты .md` | ATQEC QFI colab tests |

---

## 5. Local TDA Search Engine (Phase D + Extension)

| # | File Path | Description |
|---|-----------|-------------|
| 1 | `training/train_search_artifacts.py` | Reproducible training script (RF + KNN) |
| 2 | `models/rf_combined_v1.joblib` | RF Pipeline (StandardScaler + MultiOutput RF) — 606 MB |
| 3 | `models/knn_combined_v1.joblib` | NearestNeighbors index (7921 × 30) — 1.8 MB |
| 4 | `models/scaler_v1.joblib` | StandardScaler — 1.3 KB |
| 5 | `data/stable/feature_names.json` | 30 canonical feature names |
| 5 | `data/stable/tda_244_materials.csv` | 1993 rows, 30 features + metadata |
| 6 | `data/stable/tda_6500_materials.csv` | 5928 rows, global features + metadata |
| 6 | `data/stable/tsne_embeddings.csv` | 1993 t-SNE coordinates |
| 7 | `tda_local_api.py` | Autonomous Python module (classify, search, CLI) |
| 7 | `tda_local_api.md` | Documentation: I/O, 30 features, perf, CLI, KEM alignment |
| 7 | `tda_local_api.md` | (Same as above) |

---

## 6. Materials Lab CLI + Phase Contracts

| # | File Path | Description |
|---|-----------|-------------|
| 1 | `materials_lab_cli.py` | Main CLI entry (`lab run-tda`, `compute-nems`, `export-quantum-bundle`) |
| 2 | `unda_kem_materials_lab/tda/backend.py` | `run_tda_backend()` — ripser + placeholder backends |
| 3 | `unda_kem_materials_lab/tda/geometry.py` | `generate_point_cloud_from_z()` — simple/montecarlo/ulam modes |
| 4 | `unda_kem_materials_lab/tda/betti.py` | Betti/profile placeholders |
| 5 | `unda_kem_materials_lab/phase_c/quantum_bundle_export.py` | Quantum bundle export (stub) |
| 6 | `materials_lab-phase-c-contracts.md` | Phase C JSON contracts |
| 6 | `materials_lab-phase-c-intent.md` | Phase C intent |
| 6 | `materials_lab-phase-c-plan.md` | Phase C plan |
| 7 | `materials_lab-contracts.md` | All JSON contracts overview |
| 7 | `materials_lab-test-strategy.md` | Test strategy (regression rules) |
| 7 | `materials_lab-geometry-modes.md` | 3 geometry modes docs |
| 7 | `materials_lab-phase-c-plan.md` | Phase C plan |
| 8 | `run_smoke_phase_b.py` | Phase B smoke test |
| 8 | `run_smoke_phase_c.py` | Phase C smoke test |
| 8 | `run_smoke_phase_d.py` | Phase D smoke test (3 modes) |

---

## 7. Data Artifacts (Generated)

```
data/
├── tda_244/
│   ├── tda_244_pivot.csv           # 1993 × 14 (global TDA + labels)
│   ├── tsne_embedding.csv          # 1993 × 4 (material_id, TSNE1-3)
│   ├── tsne_local_tda.csv          # 1993 × 10 (local 30-NN PH)
│   └── high_npoints_*_128.csv      # Raw geometry point clouds
│
├── tda_6500/
│   ├── merged_6500.csv             # 5270 × (z_M + flatness + meta)
│   ├── tda_6500_pivot.csv          # 5270 × 28 (TDA features + labels)
│   ├── classification/             # Task 1: ROC, CM, AUC 0.96
│   ├── h2_analysis/                # Task 2: 8 PNG + CSV
│   ├── embedding_ph/               # Task 3: PCA/t-SNE + PH comparison
│   └── sg127_analysis/             # Task 4: visualization + JSON + sublattice map
│
└── stable/                          # Normalized for Local Search
    ├── feature_names.json
    ├── tda_244_materials.csv
    ├── tda_6500_materials.csv
    └── tsne_embeddings.csv
```

---

## 8. Scripts for Dataset Preparation (for Gemma-270M Fine-tuning)

```python
# Key source files for instruction tuning data extraction:

# 1. Core TDA + Materials texts
PRIMARY_PDFS = [
    "документы/2d материалы ( не мое) .pdf",           # 2d-materialy-ne-moe.pdf
    "документы/Топология материалы ( не мое) .pdf",   # Topologiia-materialy-ne-moe.pdf
]

# 2. Structured markdown reports (already tokenized-friendly)
MARKDOWN_REPORTS = [
    "TASK_SUMMARY.md",
    "data/tda_6500/classification/tda_6500_flatness_classification.md",
    "data/tda_6500/h2_analysis/TASK_2_H2_ANALYSIS_REPORT.md",
    "data/tda_6500/embedding_ph/TASK_3_EMBEDDING_PH_REPORT.md",
    "data/tda_6500/sg127_analysis/TASK_4_SG127_REPORT.md",
]

# 3. KEM/QEM theory base
KEM_QEM_DOCS = [
    "документы/Схема КЭМ от и до 2.md",
    "документы/KEM-4.2-manifesto-md.md",
    "документы/👾KЭM:QEM ( пространство время) Spacetime Limit Specification v0.1.md",
    "Materials–Chrono–KEM-Stack-Primer-v0.1.md",
    "документы/TemporalTransitionMetrics-v1.0.0-and-mapping.md",
    "документы/🧩Т КЭМ и симметрия Temporal-Reversibility-v0.2.md",
]

# 4. DeCogerenc / ATQEC
DECOG_DOCS = [
    "документы/⭕️DeCogerenc_Full_Analysis_Report_2025.pdf",
    "документы/💢DeCogerenc_Research_Plan_2025.md",
    "документы/ATQEC-2.0.md",
    "документы/ATQEC-2.0-QFI-plateaus.md",
]

# 5. Local Search API (code + docs)
LOCAL_SEARCH = [
    "tda_local_api.py",
    "tda_local_api.md",
    "training/train_search_artifacts.py",
]

# 6. Handoff & Task summaries
HANDOFF = [
    "handoff.md",
    "TASK_SUMMARY.md",
    "TODO.md",
]
```

---

## 9. Exact Paths Summary (Copy-Paste Ready)

```bash
# Core 2D + TDA papers
/Users/kovganovaekaterirna/2D_flat_DeCo/документы/2d материалы ( не мое) .pdf
/Users/kovganovaekaterirna/2D_flat_DeCo/документы/Топология материалы ( не мое) .pdf

# Master summaries
/Users/kovganovaekaterirna/2D_flat_DeCo/TASK_SUMMARY.md
/Users/kovganovaekaterirna/2D_flat_DeCo/handoff.md
/Users/kovganovaekaterirna/2D_flat_DeCo/TODO.md

# Task reports
/Users/kovganovaekaterirna/2D_flat_DeCo/data/tda_6500/classification/tda_6500_flatness_classification.md
/Users/kovganovaekaterirna/2D_flat_DeCo/data/tda_6500/h2_analysis/TASK_2_H2_ANALYSIS_REPORT.md
/Users/kovganovaekaterirna/2D_flat_DeCo/data/tda_6500/embedding_ph/TASK_3_EMBEDDING_PH_REPORT.md
/Users/kovganovaekaterirna/2D_flat_DeCo/data/tda_6500/sg127_analysis/TASK_4_SG127_REPORT.md

# KEM/QEM base
/Users/kovganovaekaterirna/2D_flat_DeCo/документы/Схема КЭМ от и до 2.md
/Users/kovganovaekaterirna/2D_flat_DeCo/документы/KEM-4.2-manifesto-md.md
/Users/kovganovaekaterirna/2D_flat_DeCo/документы/👾KЭM:QEM ( пространство время) Spacetime Limit Specification v0.1.md
/Users/kovganovaekaterirna/2D_flat_DeCo/документы/⭕️DeCogerenc_Full_Analysis_Report_2025.pdf
/Users/kovganovaekaterirna/2D_flat_DeCo/Materials–Chrono–KEM-Stack-Primer-v0.1.md
/Users/kovganovaekaterirna/2D_flat_DeCo/документы/🧩Т КЭМ и симметрия Temporal-Reversibility-v0.2.md
/Users/kovganovaekaterirna/2D_flat_DeCo/документы/TemporalTransitionMetrics-v1.0.0-and-mapping.md

# Local Search Engine
/Users/kovganovaekaterirna/2D_flat_DeCo/tda_local_api.py
/Users/kovganovaekaterirna/2D_flat_DeCo/tda_local_api.md
/Users/kovganovaekaterirna/2D_flat_DeCo/training/train_search_artifacts.py
/Users/kovganovaekaterirna/2D_flat_DeCo/models/rf_combined_v1.joblib
/Users/kovganovaekaterirna/2D_flat_DeCo/models/knn_combined_v1.joblib
/Users/kovganovaekaterirna/2D_flat_DeCo/models/scaler_v1.joblib
/Users/kovganovaekaterirna/2D_flat_DeCo/data/stable/feature_names.json
/Users/kovganovaekaterirna/2D_flat_DeCo/data/stable/tda_244_materials.csv
/Users/kovganovaekaterirna/2D_flat_DeCo/data/stable/tda_6500_materials.csv
/Users/kovganovaekaterirna/2D_flat_DeCo/data/stable/tsne_embeddings.csv

# DeCogerenc / ATQEC
/Users/kovganovaekaterirna/2D_flat_DeCo/документы/⭕️DeCogerenc_Full_Analysis_Report_2025.pdf
/Users/kovganovaekaterirna/2D_flat_DeCo/документы/ATQEC-2.0.md
/Users/kovganovaekaterirna/2D_flat_DeCo/документы/ATQEC-2.0-QFI-plateaus.md
/Users/kovganovaekaterirna/2D_flat_DeCo/документы/DeCogerenc-to-KEM-Integration.md.md
```

---

## 10. Files NOT Found (User Mentioned but Missing)

| Requested | Status | Actual Location / Note |
|-----------|--------|------------------------|
| `Podrobnosti-k-teorii.txt` | ❌ Not found | Possibly `документы/Суть КЭМ 2.2  .txt` (32 KB) |
| `tekst.txt` | ❌ Not found | Possibly `документы/Посты пояснения.txt` (17 KB) |
| `Skhema-KEM-ot-i-do-2.md` | ✅ Found | `документы/Схема КЭМ от и до 2.md` |
| `KEM-QEM-prostranstvo-vremia-Spacetime-Limit-Specification-v0.1.md` | ✅ Found | `документы/👾KЭM:QEM ( пространство время) Spacetime Limit Specification v0.1.md` |
| `Vnutrennii-Audit-Dokumentov-Fizicheskogo-Konsiliuma.pdf` | ✅ Found | `документы/⭕️DeCogerenc_Full_Analysis_Report_2025.pdf` |

---

## 11. Quick Start for Fine-tuning Script

```bash
cd /Users/kovganovaekaterirna/2D_flat_DeCo

# 1. Extract text from PDFs (needs pdfplumber/pymupdf)
python -c "
import pdfplumber
for p in ['документы/2d материалы ( не мое) .pdf', 'документы/Топология материалы ( не мое) .pdf']:
    with pdfplumber.open(p) as pdf:
        text = '\n'.join(page.extract_text() or '' for page in pdf.pages)
        print(text[:2000])
" > corpus_2d_tda.txt

# 2. Concatenate markdown reports
cat TASK_SUMMARY.md handoff.md TODO.md \
    data/tda_6500/classification/tda_6500_flatness_classification.md \
    data/tda_6500/h2_analysis/TASK_2_H2_ANALYSIS_REPORT.md \
    data/tda_6500/embedding_ph/TASK_3_EMBEDDING_PH_REPORT.md \
    data/tda_6500/sg127_analysis/TASK_4_SG127_REPORT.md \
    > corpus_reports.md

# 3. KEM/QEM theory
cat "документы/Схема КЭМ от и до 2.md" \
    "документы/KEM-4.2-manifesto-md.md" \
    "документы/👾KЭM:QEM ( пространство время) Spacetime Limit Specification v0.1.md" \
    "Materials–Chrono–KEM-Stack-Primer-v0.1.md" \
    "документы/🧩Т КЭМ и симметрия Temporal-Reversibility-v0.2.md" \
    > corpus_kem_qem.md

# 4. DeCogerenc/ATQEC
cat "документы/ATQEC-2.0.md" "документы/ATQEC-2.0-QFI-plateaus.md" \
    "документы/DeCogerenc-to-KEM-Integration.md.md" \
    > corpus_decoq.md

# 5. Local Search API (code + docs)
cat tda_local_api.py tda_local_api.md > corpus_local_api.md
```

---

## 12. Stats for Token Budget Planning

| Corpus | Files | Est. Tokens (approx) |
|--------|-------|---------------------|
| 2D + TDA PDFs | 2 | ~150k–300k |
| TDA Task Reports | 5 | ~15k |
| KEM/QEM Theory | 7 | ~50k |
| DeCogerenc/ATQEC | 4 | ~20k |
| Local Search (code+docs) | 2 | ~15k |
| **Total** | **~23** | **~250k–400k tokens** |

> Fits comfortably in Gemma-270M context window (8k–32k) with chunking. Use sliding window or RAG for full coverage.