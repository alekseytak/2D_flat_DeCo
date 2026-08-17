# TDA 2D Material Search API Specification

**Version**: 1.0  
**Date**: 2026-07-17  
**Status**: Draft for review  
**Scope**: External-facing API for TDA-based flat-band material search and classification

---

## 1. Overview

The TDA 2D Search API provides programmatic access to topological data analysis (TDA) features and classifiers trained on 2D material databases (Phase B/C: 6,500 materials; Phase D: 1,993 with t-SNE embeddings). It exposes:

- **Flat-band probability classifier** (binary + regression)
- **Space group / sublattice classifiers** (TDA-only features)
- **H₂ complexity KPI** (topological complexity metric)
- **Material similarity search** (TDA feature space)
- **Feature retrieval** (raw TDA vectors for downstream ML)

---

## 2. Base URL

```
Production:  https://api.2dmaterials.org/tda/v1
Staging:     https://staging-api.2dmaterials.org/tda/v1
Local Dev:   http://localhost:8080/tda/v1
```

All endpoints require `Authorization: Bearer <API_KEY>` header.

---

## 3. Authentication

| Method | Description |
|--------|-------------|
| API Key | `Authorization: Bearer sk_tda_xxx` (per-project) |
| JWT | `Authorization: Bearer <JWT>` (SSO integration) |

Rate limits: 1,000 req/min (API Key), 5,000 req/min (JWT with premium tier).

---

## 4. Core Endpoints

### 4.1 Health & Metadata

#### `GET /health`
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "model_version": "flat_rf_v3.2",
  "data_version": "phase_d_2026_07",
  "uptime_seconds": 3600
}
```

#### `GET /model/info`
```json
{
  "flat_classifier": {
    "type": "RandomForest",
    "task": ["binary", "regression"],
    "features": 17,
    "metrics": {"auc": 0.92, "r2": 0.68},
    "classes": ["flat", "non-flat"]
  },
  "space_group_classifier": {
    "type": "RandomForest",
    "task": "multiclass",
    "top_k": 10,
    "features": 17,
    "accuracy": 0.47,
    "classes": ["123", "164", "194", "221", "225", "227", "166", "167", "14", "15"]
  },
  "sublattice_classifier": {
    "type": "RandomForest",
    "task": "multiclass",
    "top_k": 10,
    "features": 17,
    "accuracy": 0.36,
    "classes": ["Te", "Se", "S", "I", "Br", "Cl", "O", "P", "As", "Sb"]
  },
  "h2_complexity_kpi": {
    "available": true,
    "geometries": ["montecarlo", "ulam", "simple"],
    "formula": "log1p(H2_sum_pers) * (1 + H2_num / 10)"
  }
}
```

---

### 4.2 Material Classification

#### `POST /classify`

**Request**:
```json
{
  "material_ids": ["2dm-1001", "2dm-1002"],
  "tasks": ["flat", "space_group", "sublattice"],
  "include_features": true,
  "include_h2_kpi": true,
  "include_shap": false
}
```

**Response**:
```json
{
  "predictions": [
    {
      "material_id": "2dm-1001",
      "flat": {
        "probability": 0.87,
        "label": "flat",
        "flatness_estimate": 0.92,
        "confidence": "high"
      },
      "space_group": {
        "top_3": [
          {"label": "221", "probability": 0.34},
          {"label": "164", "probability": 0.18},
          {"label": "225", "probability": 0.12}
        ],
        "predicted": "221",
        "confidence": "medium"
      },
      "sublattice": {
        "top_3": [
          {"label": "Te", "probability": 0.28},
          {"label": "Se", "probability": 0.22},
          {"label": "S", "probability": 0.15}
        ],
        "predicted": "Te",
        "confidence": "low"
      },
      "h2_complexity": {
        "montecarlo": {"sum_pers": 0.051, "num_intervals": 18, "H2CI": -0.12},
        "ulam": {"sum_pers": 0.118, "num_intervals": 49, "H2CI": 0.84},
        "simple": {"sum_pers": 0.0, "num_intervals": 0, "H2CI": -1.2},
        "composite": 0.21,
        "category": "Moderate"
      },
      "features": {
        "montecarlo_H1_max_persistence": 0.0059,
        "montecarlo_H1_num_intervals": 18.0,
        "montecarlo_H1_sum_persistence": 0.043,
        "ulam_H1_max_persistence": 0.118,
        "ulam_H1_num_intervals": 49.0,
        "ulam_H1_sum_persistence": 5.77,
        "simple_H1_max_persistence": 0.0,
        "simple_H1_num_intervals": 0.0,
        "simple_H1_sum_persistence": 0.0,
        "tsne_local_H0_num": 30.0,
        "tsne_local_H0_max_pers": 0.797,
        "tsne_local_H0_mean_pers": 0.333,
        "tsne_local_H1_num": 8.0,
        "tsne_local_H1_max_pers": 0.171,
        "tsne_local_H1_mean_pers": 0.113,
        "tsne_local_H2_num": 1.0,
        "tsne_local_H2_max_pers": 0.030,
        "tsne_local_H2_mean_pers": 0.030
      }
    }
  ],
  "request_id": "req_abc123",
  "processing_time_ms": 42
}
```

**Confidence thresholds**:
- `high`: prob > 0.7 (binary) / top-1 prob > 0.4 (multiclass)
- `medium`: 0.4–0.7 / 0.2–0.4
- `low`: < 0.4 / < 0.2

---

#### `POST /classify/batch`

For bulk classification (>100 materials).

**Request**:
```json
{
  "material_ids": ["2dm-1001", "2dm-1002", "..."],
  "tasks": ["flat"],
  "callback_url": "https://your-api.com/webhook/tda-results"
}
```

**Response** (immediate):
```json
{
  "batch_id": "batch_xyz789",
  "status": "accepted",
  "estimated_completion_seconds": 30
}
```

**Webhook payload** (POST to callback_url):
```json
{
  "batch_id": "batch_xyz789",
  "status": "completed",
  "results_url": "https://api.2dmaterials.org/tda/v1/batch/batch_xyz789/results",
  "expires_at": "2026-07-18T12:00:00Z"
}
```

---

### 4.3 Feature Retrieval

#### `GET /materials/{material_id}/features`

```json
{
  "material_id": "2dm-1001",
  "tda_features": {
    "global": {...},
    "local_tsne": {...}
  },
  "metadata": {
    "formula": "CePb5",
    "space_group": 47,
    "sublattice_element": "Ce",
    "flatness_score": 0.93
  },
  "embeddings": {
    "tsne_3d": {"x": -12.3, "y": 4.5, "z": 0.8}
  }
}
```

---

### 4.4 Similarity Search

#### `POST /search/similar`

Find materials with similar TDA signatures.

**Request**:
```json
{
  "query": {
    "type": "material_id",
    "value": "2dm-1001"
  },
  "k": 20,
  "feature_space": "combined",
  "filters": {
    "flatness_min": 0.5,
    "space_groups": [221, 164],
    "elements": ["Te", "Se"]
  }
}
```

Or query by feature vector:
```json
{
  "query": {
    "type": "feature_vector",
    "value": {
      "ulam_H1_max_persistence": 0.12,
      "tsne_local_H0_mean_pers": 0.33,
      "...": "..."
    }
  },
  "k": 20,
  "feature_space": "combined"
}
```

**Response**:
```json
{
  "query_id": "2dm-1001",
  "results": [
    {
      "material_id": "2dm-1045",
      "similarity": 0.94,
      "distance": 0.12,
      "formula": "LaTe3",
      "space_group": 221,
      "flatness_score": 0.91,
      "shared_features": ["H1 topology", "local connectivity"]
    }
  ],
  "feature_space": "combined",
  "k": 20
}
```

**Feature spaces**: `global`, `local_tsne`, `combined`

---

### 4.5 Flat-Band Candidate Search

#### `POST /search/flat-candidates`

**Request**:
```json
{
  "filters": {
    "flat_probability_min": 0.7,
    "flatness_estimate_min": 0.8,
    "exclude_known": true,
    "elements": ["W", "Mo", "Ta"],
    "space_groups": [164, 194, 221]
  },
  "limit": 50,
  "sort_by": "flat_probability"
}
```

**Response**:
```json
{
  "candidates": [
    {
      "material_id": "2dm-5042",
      "formula": "WTe2",
      "flat_probability": 0.94,
      "flatness_estimate": 0.96,
      "space_group": 164,
      "sublattice_element": "Te",
      "h2_complexity": 0.15,
      "tsne_coords": {"x": -5.2, "y": 12.1, "z": -0.3}
    }
  ],
  "total_matching": 234,
  "returned": 50
}
```

---

## 5. Data Model Reference

### 5.1 TDA Feature Schema

| Feature | Type | Description | Geometry |
|---------|------|-------------|----------|
| `{geom}_H1_max_persistence` | float | Max H₁ persistence | montecarlo, ulam, simple |
| `{geom}_H1_num_intervals` | int | Count of H₁ intervals | montecarlo, ulam, simple |
| `{geom}_H1_sum_persistence` | float | Sum of H₁ persistences | montecarlo, ulam, simple |
| `tsne_local_H0_num` | int | Connected components (30-NN) | t-SNE 3D |
| `tsne_local_H0_max_pers` | float | Max H₀ persistence | t-SNE 3D |
| `tsne_local_H0_mean_pers` | float | Mean H₀ persistence | t-SNE 3D |
| `tsne_local_H1_num` | int | H₁ loops (30-NN) | t-SNE 3D |
| `tsne_local_H1_max_pers` | float | Max H₁ persistence | t-SNE 3D |
| `tsne_local_H1_mean_pers` | float | Mean H₁ persistence | t-SNE 3D |
| `tsne_local_H2_num` | int | H₂ voids (30-NN) | t-SNE 3D |
| `tsne_local_H2_max_pers` | float | Max H₂ persistence | t-SNE 3D |
| `tsne_local_H2_mean_pers` | float | Mean H₂ persistence | t-SNE 3D |

### 5.2 H₂ Complexity KPI (H2CI)

```
H2CI = log1p(H2_sum_persistence) * (1 + H2_num_intervals / 10)
```

Categories:
- `Very Low`: H2CI < -0.5
- `Low`: -0.5 ≤ H2CI < 0
- `Moderate`: 0 ≤ H2CI < 0.5
- `High`: 0.5 ≤ H2CI < 1.0
- `Very High`: H2CI ≥ 1.0

---

## 6. Error Handling

| Code | Meaning | Example |
|------|---------|---------|
| 400 | Bad Request | Invalid material_id format |
| 401 | Unauthorized | Missing/invalid API key |
| 404 | Not Found | Material not in database |
| 422 | Unprocessable | Unknown task type |
| 429 | Rate Limited | Exceeded quota |
| 500 | Server Error | Model unavailable |
| 503 | Unavailable | Maintenance mode |

**Error Response**:
```json
{
  "error": {
    "code": 404,
    "message": "Material 2dm-9999 not found in database",
    "details": {"material_id": "2dm-9999"}
  },
  "request_id": "req_err_123"
}
```

---

## 7. Python Client Example

```python
from tda_2d_client import TDA2DClient

client = TDA2DClient(api_key="sk_tda_xxx", base_url="https://api.2dmaterials.org/tda/v1")

# Single classification
result = client.classify(
    material_ids=["2dm-1001", "2dm-1002"],
    tasks=["flat", "space_group", "sublattice"],
    include_h2_kpi=True
)

# Flat-band search
candidates = client.search_flat_candidates(
    flat_probability_min=0.8,
    elements=["W", "Mo"],
    limit=20
)

# Similarity search
similar = client.search_similar("2dm-1001", k=10, feature_space="combined")

# Batch (async)
batch_id = client.classify_batch(material_ids=list_of_1000_ids, tasks=["flat"])
results = client.wait_for_batch(batch_id)
```

---

## 8. Integration with KEM / QEM

### 8.1 KEM (Knowledge Embedding Model)
- TDA features → node attributes in material knowledge graph
- `flat_probability` as edge weight for "has_flat_band" relation
- `H2CI` as node property `topological_complexity`

### 8.2 QEM (Quantum Embedding Model)
- TDA feature vector concatenated with DFT embeddings
- `tsne_local_H0_mean_pers` → correlates with electron localization
- `ulam_H1_max_persistence` → proxies for band dispersion

### 8.3 Event Schema (Kafka / PubSub)
```json
{
  "event_type": "tda.classification.completed",
  "material_id": "2dm-1001",
  "timestamp": "2026-07-17T10:30:00Z",
  "payload": {
    "flat_probability": 0.87,
    "h2_complexity_composite": 0.21
  }
}
```

---

## 9. Deployment Notes

| Component | Specification |
|-----------|---------------|
| Model serving | Triton Inference Server / TorchServe |
| Feature store | Feast (Redis + Parquet) |
| Vector search | Qdrant / Milvus (HNSW, 17-dim) |
| Batch queue | Celery + Redis |
| Monitoring | Prometheus + Grafana (latency, accuracy drift) |
| A/B testing | Flag-based model version routing |

---

## 10. Versioning & Changelog

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2026-07-17 | Initial release: flat, SG, sublattice classifiers; H2CI; similarity search |

---

## 11. Contact

- **API Support**: tda-api@2dmaterials.org
- **Model Questions**: ml-team@2dmaterials.org
- **Documentation**: https://docs.2dmaterials.org/tda-api
- **Status Page**: https://status.2dmaterials.org