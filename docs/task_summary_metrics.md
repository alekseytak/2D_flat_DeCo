# TDA Classification Metrics Summary (from `docs/project/TASK_SUMMARY.md`)

**Source**: Phase B–D TDA Pipeline on 5,270 2D materials from 2DMatPedia
**Date**: 2026-07-17

---

## Dataset
- **5,270 materials** with z_M embeddings (8D) from `all_flatness_inferred_from_colab.csv`
- **Binary labels**: 2,133 flat (40%), 3,137 non-flat (60%) via `flatness_score ≥ 0.7`
- **TDA extraction**: montecarlo-256, ripser backend, 21 features (H₀/H₁/H₂)

---

## Classification Results (Task 1: Full 6500 Dataset)

| Model | AUC | Accuracy | R² (regression) |
|-------|-----|----------|-----------------|
| Logistic Regression | 0.919 | 0.901 | 0.471 |
| **Random Forest** | **0.960** | **0.941** | 0.471 |

**Conclusion**: TDA features **strongly predict** flat/non-flat (AUC 0.96), but only **moderately predict** continuous flatness_score (R²=0.47).

---

## Top Betti/Persistence Features (RF Importance)

| Rank | Feature | Importance | Description |
|------|---------|------------|-------------|
| 1 | `H0_max_pers` | 0.115 | Connected components spread |
| 2 | `H1_max_pers` | 0.105 | Longest topological loop |
| 3 | `H0_longest_death` | 0.097 | — |
| 4 | `H1_longest_death` | 0.094 | — |
| 5 | `H0_longest_pers` | 0.091 | — |

---

## H₂ Voids Analysis (Task 2)

| Dataset | Mode | N | H₂ Present | Mean H₂ Count | Mean H₂ Max Pers |
|---------|------|---|------------|---------------|------------------|
| 6500 montecarlo-256 | montecarlo | 5,270 | **98.9%** | **4.63** | **0.0069** |
| 244 montecarlo-128 | montecarlo | 200 | 69% | 3.45 | 0.0011 |
| 244 simple-128 | simple | 200 | 27% | 0.36 | 0.00027 |

**Key Finding**: **H₂ does not discriminate flat vs non-flat** (p > 0.05):
- Non-flat: mean H₂_count = 4.72
- Flat: mean H₂_count = 4.50

**Recommendation**: Suppress H₂ in flatness prediction pipelines.

---

## Embedding PH vs Synthetic Geometry (Task 3)

| Feature Set | AUC (binary_flat) | R² (flatness) |
|-------------|-------------------|---------------|
| Phase D TDA only | 0.960 | 0.471 |
| Phase D + t-SNE global | ~0.96 | ~0.47 |
| Phase D + PCA global | ~0.96 | ~0.47 |

**Conclusion**: Real embedding PH **does not improve** over Phase D synthetic geometry. Phase D montecarlo-256 is an effective, faster proxy.

---

## Space Group 127 Deep Dive (Task 4)

**Critical Finding**: The "anomaly" in SG 127 **vanishes** when non-flat materials are included.

| Feature | SG 127 (full 5270) | All (full 5270) | Ratio |
|---------|--------------------|-----------------|-------|
| H₁_max_pers | 0.083 | 0.093 | 0.89× |

In the 244-subset (pre-filtered for flat bands), SG 127 showed anomalous H₁ persistence due to selection bias (dominated by high-flatness halides: IrF₄, RhF₄, CoF₄, etc.).

---

## Recommended Production Pipeline

```
5270 materials → z_M (8D) → montecarlo-256 point clouds → ripser (H₀/H₁/H₂)
→ 21 TDA features → RandomForest → flat/non-flat (AUC 0.96) + flatness_score (R² 0.47)
```

**Skip**: UMAP (build issues), local PH (too slow), H₂ for flatness prediction.

---

## Integration into ATQEC Bridge

The bridge module (`unda_kem_materials_lab/phase_c/atqec_bridge.py`) uses these metrics as reference values:

- `RF_AUC = 0.960`
- `RF_ACC = 0.941`
- `RF_R2 = 0.471`
- Top-4 Betti features weighted equally
- H2 contribution forced to 0.0 (per finding above)
