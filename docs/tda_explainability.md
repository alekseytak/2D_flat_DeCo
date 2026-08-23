# TDA Explainability — two-layer contract

**Endpoint:** `POST /v1/tda/explain`

This endpoint implements a realistic, two-layer design:

1. **TDA computes the facts.** The pipeline returns measured/derived results
   (S_flat, NEMS, flatness KPI, Betti summary).
2. **The LLM only explains the structured fact packet.** It never invents
   measurements, materials, persistence pairs, or predictions. When no local
   model is available, a **deterministic, fact-based** explanation is returned
   instead of an empty response.

> **Important:** This is an engineering/measurement layer. It is **not**
> experimental confirmation of any physical theory (no chronons, no
> consciousness claims, no unproven material hypotheses). Output must always
> separate *Measured*, *Derived*, *Interpretation*, and *Limitations*.

---

## Request

```json
{
  "material_id": "2dm-3",
  "profile": "tda",
  "question": "Is this material flat?"
}
```

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `material_id` | `str` | yes | Material to analyze |
| `profile` | `str \| null` | no | `tda` \| `chrono` \| `ethics`; unknown → HTTP 422 |
| `question` | `str \| null` | no | Optional, limited natural-language question |

---

## Response

```json
{
  "material_id": "2dm-3",
  "model_profile": "tda",
  "source": "fact_packet_fallback",
  "measured": {
    "s_flat": 0.84646,
    "betti": { "H0_count": 12, "H1_count": 3, "H2_count": 0 }
  },
  "derived": {
    "nems": [0.62],
    "flatness_kpi_approx": [0.71]
  },
  "interpretation": "Material 2dm-3 was analyzed with the ripser_cpu TDA backend. Its measured S_flat (flatness score) is 0.84646. ...",
  "limitations": [
    "TDA features are topological summaries ...",
    "The flatness KPI in this build is a deterministic stub ...",
    "NEMS is a placeholder composite score ...",
    "No model ... invents measurements ..."
  ]
}
```

| Field | Meaning |
|-------|---------|
| `source` | `fact_packet_fallback` (no model) or `llm` (model used) |
| `measured` | Directly measured/observed values (e.g. S_flat, Betti counts) |
| `derived` | Computed scores (NEMS, flatness KPI approx) |
| `interpretation` | Free-form text (deterministic summary, or LLM output) |
| `limitations` | Fixed list of caveats; always present |

---

## Fact packet (internal)

The explanation layer receives **only** a validated `TdaFactPacket`
(`backend/app/services/tda_explainer.py`): `material_id`, `source_backend`,
`spec_version`, `s_flat`, `nems`, `flatness_kpi`, `betti_summary`, `warnings`,
`limitations`. Raw persistence diagrams, the full CSV, and model file paths
are explicitly excluded.
