# TDA Local Search API — Autonomous Local-First Interface

**Version**: 1.0  
**Dependencies**: `scikit-learn`, `pandas`, `numpy`, `joblib` — **no Redis, Qdrant, Feast, auth, or network services**  
**Artifacts**: `models/rf_combined_v1.joblib`, `models/knn_combined_v1.joblib`, `models/scaler_v1.joblib`, `data/stable/feature_names.json`  
**Data**: `data/stable/tda_244_materials.csv`, `data/stable/tsne_embeddings.csv`

---

## Purpose

Provide a **zero-infrastructure** Python interface for:

1. **Binary flatness probability** — `P(flat | TDA features)`
2. **Flatness estimate** — calibrated continuous score ∈ [0, 1]
3. **Space group prediction** — top-1 from 230 possible SGs
4. **Sublattice element prediction** — top-1 from observed elements
5. **Closest materials** — k-NN in 30-D TDA feature space
6. **Raw H₀/H₁/H₂ features** — local t-SNE 30-NN persistent homology features

All runs in-process, < 200 ms per query on CPU.

---

## Installation

```bash
pip install scikit-learn pandas numpy joblib
# Artifacts already in repo under models/ and data/stable/
```

---

## Quick Start

```python
from tda_local_api import TDALocalSearch

search = TDALocalSearch()  # loads all artifacts (~200 MB, < 2 s)

# 1) By material_id (must exist in index)
result = search.classify("2dm-1001")

# 2) By raw feature dict (for new materials)
features = {
    "global_H0_count": 255,
    "global_H1_max_pers": 0.12,
    "tsne_local_H0_mean_pers": 0.33,
    # ... all 30 features
}
result = search.classify_by_features(features)

# 3) k-NN similarity search
vec = [0.1] * 30
neighbors = search.search_similar(vec, k=5)
```

---

## Input / Output Spec

### `classify(material_id: str) -> dict`

**Input**: existing material_id from `data/stable/tda_244_materials.csv` (1 993 entries)

**Output**:

```json
{
  "binary_flat_prob": 0.87,
  "flatness_estimate": 0.92,
  "space_group": "221",
  "sublattice": "Te",
  "model_version": "rf_combined_v1",
  "h0_h1_h2": {
    "H0_num": 30,
    "H0_max_pers": 0.83,
    "H0_mean_pers": 0.35,
    "H1_num": 0,
    "H1_max_pers": 0.0,
    "H1_mean_pers": 0.0,
    "H2_num": 0,
    "H2_max_pers": 0.0,
    "H2_mean_pers": 0.0
  },
  "closest_materials": [
    ["2dm-1005", 0.12],
    ["2dm-1045", 0.15],
    ["2dm-2003", 0.18]
  ]
}
```

| Field | Type | Description |
|-------|------|-------------|
| `binary_flat_prob` | float | P(flat) from RF, calibrated |
| `flatness_estimate` | float | Heuristic continuous score = min(prob × 1.1, 1.0) |
| `space_group` | str | Predicted SG (string label) |
| `sublattice` | str | Predicted sublattice element |
| `h0_h1_h2` | dict | Local t-SNE 30-NN PH features (if available for this material) |
| `closest_materials` | list[(str, float)] | Top-5 k-NN: (material_id, Euclidean distance in scaled 30-D space) |

---

### `classify_by_features(features: dict) -> dict`

**Input**: dict of all 30 canonical feature names (see `data/stable/feature_names.json`). Missing keys → 0.0.

**Output**: Same as `classify()`, but without `h0_h1_h2` and `closest_materials` (can be added via `search_similar()` manually).

---

### `search_similar(query_vec: list[float] | np.ndarray, k: int = 5) -> list[tuple[str, float]]`

**Input**: 30-D feature vector (already scaled internally).

**Output**: List of (material_id, distance). Distance is Euclidean in **scaled** feature space.

---

### `get_features(material_id: str) -> dict | None`

Returns raw feature dict for a material_id, or None if not in index.

---

### `list_materials() -> list[str]`

Returns all 1 993 material_ids in the k-NN index.

---

## Canonical Feature Order (30 features)

Saved in `data/stable/feature_names.json`:

```json
[
  "global_H0_count", "global_H0_max_pers", "global_H0_mean_pers", "global_H0_sum_pers",
  "global_H1_count", "global_H1_max_pers", "global_H1_mean_pers", "global_H1_sum_pers",
  "global_H2_count", "global_H2_max_pers", "global_H2_mean_pers", "global_H2_sum_pers",
  "tsne_local_H0_num", "tsne_local_H0_max_pers", "tsne_local_H0_mean_pers",
  "tsne_local_H1_num", "tsne_local_H1_max_pers", "tsne_local_H1_mean_pers",
  "tsne_local_H2_num", "tsne_local_H2_max_pers", "tsne_local_H2_mean_pers",
  "simple_H1_max_persistence", "simple_H1_num_intervals", "simple_H1_sum_persistence",
  "montecarlo_H1_max_persistence", "montecarlo_H1_num_intervals", "montecarlo_H1_sum_persistence",
  "ulam_H1_max_persistence", "ulam_H1_num_intervals", "ulam_H1_sum_persistence"
]
```

- **Global H₀/H₁/H₂** (12): from Phase D synthetic geometries (simple, montecarlo, ulam)
- **Local t-SNE H₀/H₁/H₂** (9): 30-NN Vietoris–Rips on 3-D t-SNE embedding
- **Geometry-specific H₁** (9): simple / montecarlo / ulam H₁ summary stats

---

## Model Details

| Component | Spec |
|-----------|------|
| Algorithm | `MultiOutputClassifier(RandomForestClassifier(n_estimators=300, random_state=42))` |
| Targets | `binary_flat` (0/1), `space_group` (230 classes), `sublattice_element` (observed elements) |
| Preprocessing | `StandardScaler` fitted on TDA-244 (1 993 samples) |
| k-NN | `NearestNeighbors(n_neighbors=20, metric=euclidean)` on scaled 30-D features |
| Training data | TDA-244 only (has local t-SNE features + labels) |
| k-NN index | TDA-244 + TDA-6500 combined (7 921 vectors) |

**CV metrics (TDA-244, 5-fold)**:
- Flat binary AUC: ~0.92
- Space group top-10 accuracy: ~47%
- Sublattice top-10 accuracy: ~36%

---

## CLI

```bash
# Single material
python -m tda_local_api 2dm-1001

# By features (JSON)
python -m tda_local_api --features '{"global_H1_max_pers": 0.12, "tsne_local_H0_mean_pers": 0.33}'

# Batch from CSV
python -m tda_local_api --batch materials.csv --out results.json
```

Output: JSON to stdout or `--out` file.

---

## Extending the Index

To add new materials without retraining the RF:

```python
from tda_local_api import TDALocalSearch
import numpy as np
import joblib

search = TDALocalSearch()

# 1) Compute 30 features for new material
new_feats = {...}  # all 30 keys
vec = np.array([[new_feats[name] for name in search.feature_names]], dtype=float)

# 2) Scale and add to KNN index (in-memory only)
vec_scaled = search._pipe.named_steps["scaler"].transform(vec)
search._knn._fit_X = np.vstack([search._knn._fit_X, vec_scaled])
search._knn._tree = None  # force rebuild on next query
search._knn_ids.append("my-new-material")
```

To persist: re-dump `knn_combined_v1.joblib` and `feature_names.json`.

---

## Performance

| Operation | Time (Mac M2) | Memory |
|-----------|---------------|--------|
| Load artifacts | ~1.5 s | +600 MB |
| `classify(material_id)` | 3–5 ms | — |
| `classify_by_features()` | 2–4 ms | — |
| `search_similar(k=5)` | 1–2 ms | — |
| Batch 1 000 queries | ~3 s | — |

---

## Limitations

- **No hot reload** — restart process to pick up new artifacts
- **Space group / sublattice labels** are stringified integers from LabelEncoder; map to human names externally
- **Flatness estimate** is heuristic (`prob × 1.1`), not calibrated regression
- **TDA-6500 materials** have no local t-SNE features → `h0_h1_h2` will be absent
- **k-NN distances** in scaled space are not directly comparable to raw feature distances

---

## File Layout

```
2D_flat_DeCo/
├── models/
│   ├── rf_combined_v1.joblib      # Pipeline(scaler + MultiOutput RF)  ~600 MB
│   ├── knn_combined_v1.joblib     # NearestNeighbors index             ~1.8 MB
│   └── scaler_v1.joblib           # StandardScaler                     ~1 KB
├── data/stable/
│   ├── feature_names.json         # 30 feature names in canonical order
│   ├── tda_244_materials.csv      # 1 993 rows × 43 cols (features + metadata)
│   ├── tda_6500_materials.csv     # 5 928 rows × 43 cols
│   └── tsne_embeddings.csv        # 1 993 rows (material_id, TSNE1, TSNE2, TSNE3)
├── tda_local_api.py               # This module
└── training/
    └── train_search_artifacts.py  # Reproducible training script
```

---

## Regenerating Artifacts

```bash
cd /Users/kovganovaekaterirna/2D_flat_DeCo
python training/train_search_artifacts.py
```

Requires source data in `data/tda_244/` and `data/tda_6500/`.

---

## KEM Alignment

This module implements the **Physical/TDA layer** of the KEM stack:

- **Autonomous** — no external services, no network calls
- **Stateless per query** — no session, no cache
- **Deterministic** — same input → same output
- **Composable** — plug into `tda_api` (FastAPI) or `qem` (quantum embeddings) later

All “cloud” concerns (Redis, Qdrant, auth, CI/CD) live in separate layers and are **not required** for local operation.