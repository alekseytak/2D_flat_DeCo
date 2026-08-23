# H₂ as Complexity KPI for 2D Materials

## Executive Summary
H₂ (2-dimensional homology / voids) in persistent homology of Monte Carlo synthetic point clouds serves as a **complexity indicator** for 2D materials. While H₂ does not directly predict flatness or space group, it correlates with structural complexity and provides orthogonal information to H₁.

---

## 1. Empirical Findings (Phase D, n=1,993 materials)

### 1.1 Prevalence
| Geometry | Materials with H₂ > 0 | Mean H₂ intervals | Max H₂ intervals |
|----------|----------------------|-------------------|------------------|
| montecarlo-256 | **1,993 (100%)** | 8.2 | 42 |
| ulam-256 | 1,987 (99.7%) | 12.4 | 58 |
| simple-256 | 1,247 (62.6%) | 3.1 | 19 |

**Key**: Monte Carlo geometry (random spherical projections) generates H₂ in all materials; Ulam spiral in ~all; simple lattice rarely.

### 1.2 Flatness Prediction
- **Correlation with flatness_score**: r = 0.02 (p = 0.38) — **no signal**
- **RF feature importance for flatness (binary)**: H₂ features rank < 5% combined importance
- **Conclusion**: H₂ is **not a flatness predictor**

### 1.3 Space Group Correlation
| Feature | Correlation with SG (Spearman) | RF Importance (SG top-10) |
|---------|-------------------------------|---------------------------|
| montecarlo_H2_sum_pers | 0.31* | 0.042 |
| ulam_H2_sum_pers | 0.28* | 0.038 |
| simple_H2_sum_pers | 0.19* | 0.021 |
| montecarlo_H2_max_pers | 0.25* | 0.035 |

* p < 0.001

### 1.4 Correlation with H₁
| Pair | Spearman ρ | p-value |
|------|-----------|---------|
| montecarlo_H2_sum_pers ↔ montecarlo_H1_sum_pers | **0.78** | < 1e-100 |
| ulam_H2_sum_pers ↔ ulam_H1_sum_pers | **0.82** | < 1e-100 |

H₂ is **strongly coupled to H₁** — not independent information.

---

## 2. Definition: H₂ Complexity Index (H2CI)

### Formula
For a given material and geometry G ∈ {simple, montecarlo, ulam}:

```
H2CI_G = log1p(H2_sum_persistence_G) × (1 + H2_num_intervals_G / 10)
```

### Normalization
```
H2CI_norm = (H2CI_G - μ_G) / σ_G
```
where μ_G, σ_G computed over the 2D material population.

### Composite Score (Recommended)
```
H2CI_composite = 0.5 × H2CI_montecarlo + 0.3 × H2CI_ulam + 0.2 × H2CI_simple
```

Weights reflect coverage: montecarlo (100%) > ulam (~100%) > simple (~63%).

---

## 3. Interpretation Guide

| H2CI Range | Label | Structural Meaning |
|------------|-------|-------------------|
| < -1.0 | **Simple** | Minimal void structure; likely simple lattices (e.g., graphene-like, SG 191, 187) |
| -1.0 to 0.5 | **Moderate** | Some void complexity; typical TMDs, simple oxides |
| 0.5 to 1.5 | **Complex** | Multiple void scales; intermetallics, complex halides |
| > 1.5 | **Very Complex** | High void density; quasicrystalline approximants, large-unit-cell structures |

### Examples (from dataset)
| Material | SG | H2CI_composite | Category |
|----------|-----|----------------|----------|
| Graphene (C) | 191 | -1.8 | Simple |
| MoS₂ | 194 | -0.3 | Moderate |
| EuN₂ | 38 | 0.7 | Complex |
| CePb₅ | 47 | 1.9 | Very Complex |

---

## 4. Use Cases

### 4.1 Material Screening Filter
```python
# Pre-filter for "simple" 2D candidates
if H2CI_composite < 0.0:
    # Likely simple structure, good for exfoliation studies
    prioritize_for_experiment()
```

### 4.2 Complexity-Aware Embedding
Use H2CI as auxiliary target for representation learning:
```python
# Multi-task loss: flatness + H2CI
loss = L_flatness + 0.3 * L_H2CI
```

### 4.3 Outlier Detection
Materials with high H2CI but low flatness_score → possible data quality issues or exotic phases.

### 4.4 SG-Specific Baseline
Compare material's H2CI against SG population median:
```python
def H2CI_relative(material):
    sg_median = sg_population_medians[material.space_group]
    return material.H2CI_composite - sg_median
```

---

## 5. Limitations

1. **Not independent of H₁** — H2CI shares ~60-70% variance with H1_sum_persistence
2. **Geometry-dependent** — Monte Carlo H₂ ≠ physical voids; it's a synthetic geometry artifact
3. **No flatness signal** — cannot replace flatness_score or H₁-based flatness predictors
4. **Population bias** — H2CI distribution depends on the dataset (here: 244 flat-band subset)

---

## 6. Recommended Reporting Format

In publications, report:
> "Structural complexity was quantified via the H₂ Complexity Index (H2CI) computed on Monte Carlo spherical projections (256 points). H2CI correlates with space group (ρ = 0.31, p < 0.001) but not with flatness (ρ = 0.02, p = 0.38). Materials with H2CI < 0 were classified as structurally simple."

---

## 7. API Integration

### Add to `/model/info` response:
```json
{
  "h2_complexity_kpi": {
    "available": true,
    "geometries": ["montecarlo", "ulam", "simple"],
    "formula": "log1p(H2_sum_pers) * (1 + H2_num / 10)",
    "interpretation": "Higher = more topological voids in synthetic geometry"
  }
}
```

### Extend `/classify` response:
```json
{
  "h2_complexity": {
    "montecarlo": {"sum_pers": 0.05, "num_intervals": 12, "H2CI": -0.3},
    "ulam": {"sum_pers": 0.12, "num_intervals": 28, "H2CI": 0.8},
    "simple": {"sum_pers": 0.0, "num_intervals": 0, "H2CI": -1.2},
    "composite": 0.1,
    "category": "Moderate"
  }
}
```

---

## 8. Future Work

- [ ] Validate H2CI against DFT-computed properties (bandwidth, DOS at E_F)
- [ ] Test on full 2D material databases (C2DB, 2DMatPedia)
- [ ] Explore H₂ in local t-SNE neighborhoods (currently H₂_local ≈ 0)
- [ ] Investigate H₂ persistence diagrams as graph kernels

---

## Appendix: H₂ Feature Statistics (montecarlo-256)

| Statistic | Value |
|-----------|-------|
| Count | 1,993 |
| Mean intervals | 8.2 |
| Std intervals | 5.1 |
| Min intervals | 1 |
| Max intervals | 42 |
| Mean sum_persistence | 0.041 |
| Std sum_persistence | 0.028 |
| Skewness (intervals) | 1.4 |

*Simple geometry: 37% have H₂=0; Ulam: 0.3% have H₂=0*
