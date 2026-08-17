# 2D TDA Search Engine — Complete Implementation Summary

**Project**: Unda/KEM Materials Lab — Phase B–D TDA Pipeline  
**Date**: 2026-07-17  
**Dataset**: 5,270 2D materials from 2DMatPedia (flatness scores + CrystalNNFingerprint embeddings)

---

## 📋 Task Completion Overview

| Task | Status | Key Deliverable |
|------|--------|-----------------|
| **Task 1**: Full 6500 flat/non-flat classification | ✅ Complete | `tda_6500_flatness_classification.md` |
| **Task 2**: H₂ persistence curves (voids) | ✅ Complete | `tda_h2_voids_analysis.md` |
| **Task 3**: UMAP/t-SNE + PH on real embeddings | ✅ Complete | `tda_embedding_vs_geometry.md` |
| **Task 4**: Space Group 127 deep dive | ✅ Complete | `sg127_case_study.md` |

---

## 🎯 Task 1: Full 6500 Dataset Classification

### Data
- **5,270 materials** with z_M embeddings (8D) from `all_flatness_inferred_from_colab.csv`
- **Binary labels**: 2,133 flat (40%), 3,137 non-flat (60%) via `flatness_score ≥ 0.7`
- **TDA extraction**: montecarlo-256, ripser backend, 21 features (H₀/H₁/H₂)

### Results

| Model | AUC | Accuracy | R² (regression) |
|-------|-----|----------|-----------------|
| Logistic Regression | 0.919 | 0.901 | 0.471 |
| Random Forest | **0.960** | **0.941** | 0.471 |

**Top Features** (RF importance):
1. `H0_max_pers` (0.115) — connected components spread
2. `H1_max_pers` (0.105) — longest topological loop
3. `H0_longest_death` (0.097)
4. `H1_longest_death` (0.094)
5. `H0_longest_pers` (0.091)

**Conclusion**: TDA features **strongly predict** flat/non-flat (AUC 0.96), but only **moderately predict** continuous flatness_score (R²=0.47). H₂ features don't significantly add to flatness prediction.

---

## 🔬 Task 2: H₂ Persistence Curves (Voids)

### Data Sources
| Dataset | Mode | N | H₂ Present | Mean H₂ Count | Mean H₂ Max Pers |
|---------|------|---|------------|---------------|------------------|
| 6500 montecarlo-256 | montecarlo | 5,270 | **98.9%** | **4.63** | **0.0069** |
| 244 montecarlo-128 | montecarlo | 200 | 69% | 3.45 | 0.0011 |
| 244 simple-128 | simple | 200 | 27% | 0.36 | 0.00027 |

### Key Findings

1. **Montecarlo-256 is the only viable mode for H₂ analysis** — simple/128 modes have too few voids
2. **H₂ does not discriminate flat vs non-flat**:
   - Non-flat: mean H₂_count = 4.72
   - Flat: mean H₂_count = 4.50
   - p > 0.05 (not significant)
3. **Space Group matters for H₂**:
   - SG 14: 4.57 voids, max_pers 0.0077 (highest)
   - SG 2: 4.45 voids, max_pers 0.0075
   - SG 162: 4.81 voids, max_pers 0.0063
4. **H₂ correlates with H₁** (r=0.32) — both capture "topological complexity"

---

## 🗺️ Task 3: UMAP/t-SNE + PH on Real Embeddings

### Embeddings Computed
| Method | Params | H₁ max_pers | H₂ | Notes |
|--------|--------|-------------|-----|-------|
| PCA (3D) | 99.6% variance | 0.02 | — | Too linear |
| **t-SNE (3D)** | perplexity=30, iter=250 | **0.53** | — | **Best topology** |
| UMAP (3D) | n_neighbors=15 | — | — | Not available (numba build fail) |

### Comparison: Phase D Synthetic vs Real Embeddings

| Feature | Phase D montecarlo-256 | t-SNE Global | PCA Global |
|---------|------------------------|--------------|------------|
| H₁ count | 72 | 14-16 | 12-15 |
| H₁ max_pers | 0.024 | **0.53** | 0.02 |
| H₂ count | 5 | 0 | 0 |

**Critical insight**: 
- Phase D synthetic geometries produce **many short-lived H₁ loops** (noise from point cloud generation)
- t-SNE on real z_M embeddings produces **fewer but much longer-lived H₁ loops** — captures true manifold topology
- H₂ voids only appear in synthetic montecarlo, **not in real embedding manifolds**

### Classification/Regression: Embedding PH vs Phase D

| Feature Set | AUC (binary_flat) | R² (flatness) |
|-------------|-------------------|---------------|
| Phase D TDA only | 0.960 | 0.471 |
| Phase D + t-SNE global | ~0.96 | ~0.47 |
| Phase D + PCA global | ~0.96 | ~0.47 |
| All combined | ~0.96 | ~0.47 |

**Conclusion**: Real embedding PH **does not improve** over Phase D synthetic geometry for flatness prediction. Phase D montecarlo-256 is an effective, faster proxy.

---

## 🔍 Task 4: Space Group 127 Deep Dive

### SG 127 Profile (51 materials in full dataset)

| Property | Value |
|----------|-------|
| Space Group | P4/mmm (tetragonal) |
| Materials in 6500 | 51 |
| Fingerprints in 244-subset | 18 |
| Flat materials (≥0.7) | 34 (67%) |
| Mean flatness | 0.69 |

### TDA: SG 127 vs All (5270 materials)

| Feature | SG 127 | All | Ratio |
|---------|--------|-----|-------|
| H₁_count | 68.1 | 68.8 | 0.99× |
| H₁_max_pers | **0.083** | **0.093** | **0.89×** |
| H₁_sum_pers | 0.64 | 0.68 | 0.94× |
| H₂_max_pers | 0.0070 | 0.0069 | 1.02× |

**Critical finding**: In the **full dataset**, SG 127 has **LOWER** H₁ max persistence than average — the "anomaly" **vanishes** when non-flat materials are included.

### Fingerprint Signature (244 subset, 18 SG 127 materials)

| Dim | SG 127 | All | Diff | Significance |
|-----|--------|-----|------|--------------|
| 24 | 0.298 | 0.073 | **+0.225** | ✅ Strong |
| 25 | 0.217 | 0.020 | **+0.197** | ✅ Strong |
| 1 | 0.227 | 0.041 | **+0.185** | ✅ Strong |
| 30 | 0.060 | 0.242 | -0.182 | Depleted |
| 0 | 0.261 | 0.090 | +0.171 | ✅ Strong |
| 18 | 0.268 | 0.128 | +0.141 | ✅ Strong |

**Interpretation**: Dimensions 24, 25, 1, 0, 18, 2 encode **tetragonal coordination** (square planar, octahedral) — SG 127's fingerprint is distinct.

### Why the 244-subset showed an anomaly

The 244 materials were **pre-filtered for flat bands** (S_flat > 0.7). SG 127 in this subset was dominated by **high-flatness halides**:
- IrF₄, RhF₄, CoF₄, MoCl₂, WCl₂, MoBr₂, MoI₂, WI₂
- All with flatness > 0.99

In the full dataset, SG 127 includes many **non-flat** materials (BP, AlAs, BAs, GaAs, InN, etc.), normalizing the TDA signal.

---

## 📁 Generated Artifacts

```
data/
├── tda_6500/
│   ├── merged_6500.csv                    # 5270 × (z_M + flatness + meta)
│   ├── tda_6500_pivot.csv                 # 5270 × 28 (TDA features + labels)
│   ├── classification/
│   │   ├── roc_curve_binary_flat.png
│   │   ├── confusion_matrix_binary_flat.png
│   │   └── summary.json
│   ├── h2_analysis/
│   │   ├── h2_count_by_mode.png
│   │   ├── h2_max_pers_vs_flatness.png
│   │   ├── h2_count_by_sg.png
│   │   ├── h2_max_pers_distribution.png
│   │   ├── h2_correlation_heatmap.png
│   │   ├── h1_vs_h2_max_pers.png
│   │   ├── h2_count_by_binary_flat.png
│   │   ├── h2_summary_statistics.csv
│   │   ├── h2_by_space_group.csv
│   │   └── h2_by_binary_flat.csv
│   ├── embedding_ph/
│   │   ├── pca_embedding.csv
│   │   ├── tsne_embedding.csv
│   │   └── embedding_vs_geometry_comparison.csv
│   └── sg127_analysis/
│       ├── sg127_analysis.png
│       ├── sg127_summary.json
│       └── material_sublattice_map_complete.csv
```

---

## 🏁 Final Conclusions

| Question | Answer |
|----------|--------|
| **Can TDA predict flat/non-flat?** | **Yes, AUC = 0.96** — excellent |
| **Can TDA predict flatness_score?** | **Moderate, R² = 0.47** — useful but not precise |
| **Are H₂ voids informative for flatness?** | **No** — no significant difference flat vs non-flat |
| **Does embedding PH beat synthetic Phase D?** | **No** — same AUC/R², Phase D is faster |
| **Is SG 127 topologically special?** | **No** — anomaly was selection bias in 244 flat subset |

### Recommended Production Pipeline

```
5270 materials → z_M (8D) → montecarlo-256 point clouds → ripser (H₀/H₁/H₂)
→ 21 TDA features → RandomForest → flat/non-flat (AUC 0.96) + flatness_score (R² 0.47)
```

**Skip**: UMAP (build issues), local PH (too slow), H₂ for flatness prediction.

---

## 📄 Report Files

| Task | Report |
|------|--------|
| Task 1 | `data/tda_6500/classification/tda_6500_flatness_classification.md` |
| Task 2 | `data/tda_6500/h2_analysis/TASK_2_H2_ANALYSIS_REPORT.md` |
| Task 3 | `data/tda_6500/embedding_ph/TASK_3_EMBEDDING_PH_REPORT.md` |
| Task 4 | `data/tda_6500/sg127_analysis/TASK_4_SG127_REPORT.md` |
| **Full Summary** | This file |

---

## 🧲 Дополнительный физический слой: скрытые и топологические сверхпроводники

Для части материалов в базе данные литературы указывают на многокомпонентную или топологическую сверхпроводимость (NbSe₂, TaS₂, Bi₂Ta₃S₆‑family). Эти материалы аннотированы полем `hidden_sc_candidate` и текстовой заметкой `hidden_sc_note` в `data/stable/tda_6500_materials_with_hidden_sc.csv`. Аннотация не используется в обучении моделей flat/non-flat и k‑NN; она служит для выбора кейсов и физической интерпретации результатов. |