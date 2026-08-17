# Exact File Paths for Fine-tuning Dataset Preparation

**Generated**: 2026-07-18  
**Purpose**: Copy-paste into dataset preparation script

---

## Core 2D + TDA Papers (PDF)

```
2d_materials_pdf:           /Users/kovganovaekaterirna/2D_flat_DeCo/документы/2d материалы ( не мое) .pdf
topology_materials_pdf:     /Users/kovganovaekaterirna/2D_flat_DeCo/документы/Топология материалы ( не мое) .pdf
```

## Project Reports (Markdown)

```
handoff_md:                 /Users/kovganovaekaterirna/2D_flat_DeCo/handoff.md
task_summary_md:            /Users/kovganovaekaterirna/2D_flat_DeCo/TASK_SUMMARY.md
todo_md:                    /Users/kovganovaekaterirna/2D_flat_DeCo/TODO.md
tda_6500_classification_md: /Users/kovganovaekaterirna/2D_flat_DeCo/data/tda_6500/classification/tda_6500_flatness_classification.md
tda_h2_analysis_md:         /Users/kovganovaekaterirna/2D_flat_DeCo/data/tda_6500/h2_analysis/TASK_2_H2_ANALYSIS_REPORT.md
tda_embedding_ph_md:        /Users/kovganovaekaterirna/2D_flat_DeCo/data/tda_6500/embedding_ph/TASK_3_EMBEDDING_PH_REPORT.md
sg127_report_md:            /Users/kovganovaekaterirna/2D_flat_DeCo/data/tda_6500/sg127_analysis/TASK_4_SG127_REPORT.md
```

## KEM/QEM Theory (Markdown)

```
kem_schema_md:              /Users/kovganovaekaterirna/2D_flat_DeCo/документы/Схема КЭМ от и до 2.md
kem_manifesto_md:           /Users/kovganovaekaterirna/2D_flat_DeCo/документы/KEM-4.2-manifesto-md.md
kem_qem_spacetime_md:       /Users/kovganovaekaterirna/2D_flat_DeCo/документы/👾KЭM:QEM ( пространство время) Spacetime Limit Specification v0.1.md
materials_chrono_kem_md:    /Users/kovganovaekaterirna/2D_flat_DeCo/Materials–Chrono–KEM-Stack-Primer-v0.1.md
kem_temporal_reversibility_md: /Users/kovganovaekaterirna/2D_flat_DeCo/документы/🧩Т КЭМ и симметрия Temporal-Reversibility-v0.2.md
temporal_transition_metrics_md: /Users/kovganovaekaterirna/2D_flat_DeCo/документы/TemporalTransitionMetrics-v1.0.0-and-mapping.md
```

## DeCogerenc / ATQEC (Markdown + PDF)

```
decog_full_pdf:             /Users/kovganovaekaterirna/2D_flat_DeCo/документы/⭕️DeCogerenc_Full_Analysis_Report_2025.pdf
atqec_2_md:                 /Users/kovganovaekaterirna/2D_flat_DeCo/документы/ATQEC-2.0.md
atqec_qfi_md:               /Users/kovganovaekaterirna/2D_flat_DeCo/документы/ATQEC-2.0-QFI-plateaus.md
decog_kem_integration_md:   /Users/kovganovaekaterirna/2D_flat_DeCo/документы/DeCogerenc-to-KEM-Integration.md.md
```

## Local TDA Search Engine (Code + Docs)

```
tda_local_api_py:           /Users/kovganovaekaterirna/2D_flat_DeCo/tda_local_api.py
tda_local_api_md:           /Users/kovganovaekaterirna/2D_flat_DeCo/tda_local_api.md
train_script_py:            /Users/kovganovaekaterirna/2D_flat_DeCo/training/train_search_artifacts.py
```

## Model Artifacts (Joblib)

```
rf_model:                   /Users/kovganovaekaterirna/2D_flat_DeCo/models/rf_combined_v1.joblib
knn_index:                  /Users/kovganovaekaterirna/2D_flat_DeCo/models/knn_combined_v1.joblib
scaler:                     /Users/kovganovaekaterirna/2D_flat_DeCo/models/scaler_v1.joblib
```

## Stable Data (CSV + JSON)

```
feature_names_json:         /Users/kovganovaekaterirna/2D_flat_DeCo/data/stable/feature_names.json
tda_244_materials_csv:      /Users/kovganovaekaterirna/2D_flat_DeCo/data/stable/tda_244_materials.csv
tda_6500_materials_csv:     /Users/kovganovaekaterirna/2D_flat_DeCo/data/stable/tda_6500_materials.csv
tsne_embeddings_csv:        /Users/kovganovaekaterirna/2D_flat_DeCo/data/stable/tsne_embeddings.csv
```

## Other Key Files

```
tda_2d_search_api_md:       /Users/kovganovaekaterirna/2D_flat_DeCo/tda_2d_search_api.md
tda_h2_complexity_kpi_md:   /Users/kovganovaekaterirna/2D_flat_DeCo/tda_h2_complexity_kpi.md
paper_results_section_md:   /Users/kovganovaekaterirna/2D_flat_DeCo/paper_results_section.md
local_tda_results_md:       /Users/kovganovaekaterirna/2D_flat_DeCo/local_tda_results.md
tpms_geometry_md:           /Users/kovganovaekaterirna/2D_flat_DeCo/tpms-geometry-from-tda.md
materials_lab_cli_py:       /Users/kovganovaekaterirna/2D_flat_DeCo/materials_lab_cli.py
```

---

## Python Dict for Script

```python
PATHS = {
    # PDFs
    "2d_materials_pdf": "документы/2d материалы ( не мое) .pdf",
    "topology_materials_pdf": "документы/Топология материалы ( не мое) .pdf",
    
    # Core reports
    "handoff_md": "handoff.md",
    "task_summary_md": "TASK_SUMMARY.md",
    "todo_md": "TODO.md",
    "tda_6500_classification_md": "data/tda_6500/classification/tda_6500_flatness_classification.md",
    "tda_h2_analysis_md": "data/tda_6500/h2_analysis/TASK_2_H2_ANALYSIS_REPORT.md",
    "tda_embedding_ph_md": "data/tda_6500/embedding_ph/TASK_3_EMBEDDING_PH_REPORT.md",
    "sg127_report_md": "data/tda_6500/sg127_analysis/TASK_4_SG127_REPORT.md",
    
    # KEM/QEM
    "kem_schema_md": "документы/Схема КЭМ от и до 2.md",
    "kem_manifesto_md": "документы/KEM-4.2-manifesto-md.md",
    "kem_qem_spacetime_md": "документы/👾KЭM:QEM ( пространство время) Spacetime Limit Specification v0.1.md",
    "materials_chrono_kem_md": "Materials–Chrono–KEM-Stack-Primer-v0.1.md",
    "kem_temporal_reversibility_md": "документы/🧩Т КЭМ и симметрия Temporal-Reversibility-v0.2.md",
    "temporal_transition_metrics_md": "документы/TemporalTransitionMetrics-v1.0.0-and-mapping.md",
    
    # DeCogerenc/ATQEC
    "decog_full_pdf": "документы/⭕️DeCogerenc_Full_Analysis_Report_2025.pdf",
    "atqec_2_md": "документы/ATQEC-2.0.md",
    "atqec_qfi_md": "документы/ATQEC-2.0-QFI-plateaus.md",
    "decog_kem_integration_md": "документы/DeCogerenc-to-KEM-Integration.md.md",
    
    # Local Search Engine
    "tda_local_api_py": "tda_local_api.py",
    "tda_local_api_md": "tda_local_api.md",
    "train_script_py": "training/train_search_artifacts.py",
    
    # Artifacts
    "rf_model": "models/rf_combined_v1.joblib",
    "knn_index": "models/knn_combined_v1.joblib",
    "scaler": "models/scaler_v1.joblib",
    
    # Stable data
    "feature_names_json": "data/stable/feature_names.json",
    "tda_244_materials_csv": "data/stable/tda_244_materials.csv",
    "tda_6500_materials_csv": "data/stable/tda_6500_materials.csv",
    "tsne_embeddings_csv": "data/stable/tsne_embeddings.csv",
}
```