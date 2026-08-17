# quantum-bundle-integration-plan.md

## Purpose
This document defines the **integration mapping** between `materials_lab` **Quantum Bundle** artifacts and the **ATQEC / DeCogerenc / KEM** layers.  
It is intentionally **architecture-only**: no integration code is included.

The goal is to make future implementation unambiguous—so we do not “guess” what each `quantumPayload` field should mean downstream.

---

## What a Quantum Bundle contains (Phase C)
The exporter `unda_kem_materials_lab/phase_c/quantum_bundle_export.py` emits a JSON object with:

- `specVersion`: `materials_lab.quantum-bundle.v0`
- `sourceArtifacts`: references counts for TDA / NEMS / Flatness-KPI
- `quantumPayload`:
  - `DeCogerencSignature`
  - `TemporalTransitionMetrics`
  - `KEMContext`
- `debug` (non-contract aid): partial id lists

---

## Mapping to ATQEC

### Targets inside ATQEC
In the ATQEC layer we assume these conceptual targets exist:

- **RawQuantumBundle** (raw input bundle / envelope)
- **TemporalMetrics** (time/evolution related KPIs)
- **TemporalTransitionMetrics** (metrics describing transitions between temporal states)

### Field mapping

#### 1) Quantum Bundle → RawQuantumBundle
Map the *whole* Quantum Bundle object (or its `quantumPayload` subtree) into ATQEC’s `RawQuantumBundle`:

- `quantumPayload.DeCogerencSignature` → raw “decoherence signature inputs”
- `quantumPayload.TemporalTransitionMetrics` → raw “temporal transition inputs”
- `quantumPayload.KEMContext` → raw “contextual / domain inputs”
- `sourceArtifacts` → auxiliary provenance (counts + specVersions)

**Rationale:** ATQEC’s internal logic typically needs both:
- temporal-transition signals,
- decoherence signature context,
- and traceability to upstream computation artifacts.

#### 2) Quantum Bundle → TemporalMetrics
`TemporalMetrics` should be derived/assembled by ATQEC from:

- `quantumPayload.TemporalTransitionMetrics`:
  - `coherenceProxy` (used as a proxy coherence/temporal stability metric)

**Rationale:** in Phase C the bundle uses a deterministic “proxy” field (`coherenceProxy`) instead of full physics, but it already provides the required scalar anchor for ATQEC temporal evaluation.

#### 3) Quantum Bundle → TemporalTransitionMetrics
The ATQEC structure `TemporalTransitionMetrics` is mapped **directly** from:

- `quantumPayload.TemporalTransitionMetrics.coherenceProxy`

**Rationale:** this is the only temporal-transition metric currently emitted by the Phase C stub. Once the real backend exists, ATQEC can extend the mapping without changing bundle envelope semantics.

---

## Mapping to DeCogerencSignature

### Signature target
`quantumPayload.DeCogerencSignature` is the exported, Phase C-level **decoherence signature** container.

### How `metricsStub` elements participate
In Phase C we attach interpretability via `metricsStub`-style fields conceptually represented inside the signature payload.

The following `metricsStub` elements are the intended contributors:

- `coherenceApprox`
  - participates in determining **coherence / temporal reliability**
  - influences the signature’s temporal-stability interpretation

- `topologicalComplexityApprox`
  - participates in determining **structure complexity / resilience**
  - influences the signature’s “topological suitability” interpretation

- `candidateChronoHotspots`
  - participates in identifying **where temporal transitions are more likely to matter**
  - influences confidence / candidate weighting in the signature interpretation

### What ATQEC/DeCogerenc should do with this today
Until the full Phase D real mapping is implemented, ATQEC/DeCogerenc should treat the signature as:
- **a deterministic placeholder** carrier of coherent scalar proxies,
- whose internal fields may be upgraded later while preserving schema.

In short: DeCogerenc should consume `DeCogerencSignature` as the canonical signature output, and **may** optionally consult `metricsStub` components for explainability.

---

## Mapping to KEMContext

### KEMContext target
`quantumPayload.KEMContext` is the context block used by the KEM layer (domain + sources + KPI linkage + HIL/G-AR-NS compatibility).

### How to align with “KEM 4.5 contexts”
KEMContext should be aligned to KEM 4.5 context slots (examples: domain, sources, KPI blocks, and connections to G‑AR‑NS / HIL).

Proposed alignment for Phase C:

#### 1) Domain / Notes
- `quantumPayload.KEMContext.notes`:
  - used to tag the payload as Phase C stub payload
  - informs downstream systems that physics-grade computation is not yet present

#### 2) KPI linkage
- `sourceArtifacts.flatnessKpi.count`, `sourceArtifacts.nems.count`, `sourceArtifacts.tda.count`
  - used as KPI-block provenance anchors
  - downstream can associate “which upstream families produced the signature”

#### 3) Connections to G‑AR‑NS / HIL (conceptual)
- `quantumPayload.KEMContext` is expected to include (eventually) references to:
  - domain classification used by G‑AR‑NS routing,
  - HIL context windows used by interface layers.

For Phase C the integration layer should:
- accept KEMContext as a stub context container,
- attach it to KEM execution context without requiring those deeper references yet.

---

## Contract / Schema Stability Notes
To ensure schema stability:

1) **Do not rename** `quantumPayload` keys in Phase C:
   - `DeCogerencSignature`
   - `TemporalTransitionMetrics`
   - `KEMContext`

2) Keep `TemporalTransitionMetrics` at least containing `coherenceProxy` (proxy scalar).

3) Keep `DeCogerencSignature` deterministic and schema-stable; add new keys only under:
   - `DeCogerencSignature.*` for signature extension.

4) Keep `KEMContext.notes` present; downstream uses it as a guardrail.

---

## Future extension points (no code here)
When real TDA and real quantum mapping becomes available, these upgrades should not break ATQEC/KEM integration:

- Add more temporal metrics into `TemporalTransitionMetrics` (e.g., betti-stability derived scalar)
- Add more interpretability fields into `DeCogerencSignature` (e.g., per-metric contributions)
- Enrich `KEMContext` with domain/source/KPI bindings while preserving existing keys.
