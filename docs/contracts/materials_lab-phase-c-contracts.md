# materials-lab Phase C contracts (stubs + deterministic physics-inspired approx)

## 1) Flatness-KPI Contract — `materials_lab.flatness-kpi.v0`

### Output shape
- JSON **list** of KPI objects: `[ {...}, {...} ]`

### Per-item required fields (current implementation)
- `specVersion`: `"materials_lab.flatness-kpi.v0"`
- `structureId`: string
- `bandwidthApprox`: number (>= 0 recommended)
- `dosPeakApprox`: number (>= 0 recommended)
- `flatnessScoreApprox`: number in **[0,1]**
- `kagomeFlag`: boolean
- `notes`: string
  - must explicitly state it is **physics-inspired approximate, not full DFT Stotal**

#### Computation note (deterministic, no DFT/ML)
For each structure, current implementation is:
- `S_bandwidth = cos_transform_like_threshold(bandwidthApprox, threshold=0.3)`
- `S_DOS = normalized_dos_peak(dosPeakApprox)`
- `flatnessScoreApprox = combine(S_bandwidth, S_DOS)` with clipping to [0,1]

This is **physics-inspired approximate**, not a physically exact `Stotal`.

#### Example (matches smoke-test intent)
Below example reflects the contract expectation:
- “flat” has `flatnessScoreApprox > 0.8`
- “non-flat” has `flatnessScoreApprox < 0.3`

```json
[
  {
    "specVersion": "materials_lab.flatness-kpi.v0",
    "structureId": "s_flat",
    "bandwidthApprox": 0.05,
    "dosPeakApprox": 10.0,
    "flatnessScoreApprox": 0.82,
    "kagomeFlag": true,
    "notes": "physics-inspired approximate score (approx, not exact Stotal): bandwidthApprox via cosine-transform threshold=0.3 + normalized dosPeakApprox; inspired by Wang et al., Sci. Adv. 12, eaea3611 (2026), bandwidth+DOS style"
  },
  {
    "specVersion": "materials_lab.flatness-kpi.v0",
    "structureId": "s_nonflat",
    "bandwidthApprox": 0.9,
    "dosPeakApprox": 0.05,
    "flatnessScoreApprox": 0.25,
    "kagomeFlag": false,
    "notes": "physics-inspired approximate score (approx, not exact Stotal): bandwidthApprox via cosine-transform threshold=0.3 + normalized dosPeakApprox; inspired by Wang et al., Sci. Adv. 12, eaea3611 (2026), bandwidth+DOS style"
  }
]
```

> If `bandwidthApprox`/`dosPeakApprox` are absent in input, the current code falls back to a deterministic hashing stub (but Phase C “not-stub” mode expects those fields).

---

## 2) Quantum Bundle Export Contract — `materials_lab.quantum-bundle.v0`

### Output shape
- JSON **object** (single bundle)

### Top-level required fields (current implementation)
- `specVersion`: `"materials_lab.quantum-bundle.v0"`
- `bundleId`: string
- `sourceArtifacts`: object (counts + specVersions)
- `quantumPayload`: object with stub sections
  - `DeCogerencSignature`
  - `TemporalTransitionMetrics`
  - `KEMContext`
- `temporalEnvelope`: object
  - `startTime`: number (stub)
  - `endTime`: number (stub)
  - `temporalComplexityStub`: number (stub)
- `metricsStub`: object
  - `coherenceApprox`
  - `topologicalComplexityApprox`
  - `candidateChronoHotspots` (integer deterministic hotspot score in the current implementation)

### Contract note
- This is an export payload for ATQEC/DeCogerenc ingestion.
- It is **still a stub for DeCogerenc/TemporalTransitionMetrics physics**, but the envelope + metricsStub are deterministic and meaningful for downstream wiring.

#### Example (shape matches `build_quantum_bundle(...)` and `export_quantum_bundle(...)`)
```json
{
  "specVersion": "materials_lab.quantum-bundle.v0",
  "bundleId": "bundle_1_1_2",
  "sourceArtifacts": {
    "tda": { "specVersion": "materials_lab.tda.v0", "count": 1 },
    "nems": { "specVersion": "compute-nems-placeholder", "count": 1 },
    "flatnessKpi": { "specVersion": "materials_lab.flatness-kpi.v0", "count": 2 }
  },
  "quantumPayload": {
    "DeCogerencSignature": {
      "version": "decoherence.signature.v0-placeholder",
      "coherenceApprox": 0.74,
      "avgFlatnessScoreApprox": 0.54,
      "avgNemsScore": 0.50
    },
    "TemporalTransitionMetrics": {
      "version": "temporal.transition.metrics.v0-placeholder",
      "coherenceProxy": 0.74,
      "topologicalComplexityApprox": 0.60
    },
    "KEMContext": {
      "version": "kem.context.v0-placeholder",
      "notes": "Phase C export stub; intended for ATQEC/DeCogerenc integration. No real physics yet."
    }
  },
  "temporalEnvelope": {
    "startTime": 0.18,
    "endTime": 0.76,
    "temporalComplexityStub": 0.48
  },
  "metricsStub": {
    "coherenceApprox": 0.74,
    "topologicalComplexityApprox": 0.60,
    "candidateChronoHotspots": ["s_flat"]
  }
}
```

---

## 3) Error-path Contract Notes (design expectations for further thorough testing)

For the current implementation, the following cases are treated as “normal failure modes” and must yield:
- a clear error message
- non-zero exit code
- no partially written output JSON

### Must-handle error cases (design expectations)
- **Empty flatness-KPI list**
  - export should fail with a controlled, human-readable error (no output file)
- **Empty NEMS/Phase B input**
  - export should fail with controlled, human-readable error (no output file)
- **Wrong `specVersion` in any input JSON**
  - export should print explicit mismatch message + non-zero exit code

### Smoke-test coverage status
- The provided smoke test verifies happy-path wiring and minimal contract keys.
- These additional negative cases are **not fully covered** by smoke tests yet; they are specified here as design expectations for the next “thorough testing” pass.


=======
