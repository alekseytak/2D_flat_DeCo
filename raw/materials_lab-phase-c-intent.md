# materials-lab Phase C intent (architecture only)

## Chrono / Microtubule Relevance
Phase C produces **flatness-aware selection signals** and an **ATQEC-ready quantum bundle** that can be consumed by chrono-/microtubule-style models.

- **flatness-KPI → candidate correlation set**
  - Flatness-KPI acts as a deterministic “materials readiness” score.
  - In chrono/microtubule models, this score can gate which candidate configurations are allowed to influence temporal coherence pathways (e.g., selecting “strong candidates” vs “noise candidates” before expensive temporal evolution).

- **quantum bundle → temporal structure artifacts**
  - The quantum bundle is designed to be the **exchange object** between the materials side and the chrono/ATQEC/DeCogerenc side.
  - It carries placeholders (today) for:
    - `DeCogerencSignature`-like structures
    - `TemporalTransitionMetrics`-like structures
    - `KEMContext`-like payloads
  - Even as stubs, the bundle fixes the **shape and integration contract** so the later implementation can “drop in” real temporal mappings without changing upstream materials logic.

**Net effect:**  
`flatness-KPI` narrows the search space → `quantum bundle` becomes the temporal/quantum artifact that anchors the next-stage temporal metrics.

---

## Relation to G-AR-NS and KEM HIL
This section maps the lab pipeline onto the conceptual split used by G-AR-NS and the KEM Human Interface Layer (HIL).

### Materials side (lab)
- **2D structures + kagome flags**
  - Represent physical/topological intent and coarse lattice identity.
- **flatness-KPI**
  - Represents an initial “flatness plausibility” feature for candidates.

### Sensor side (G-AR-NS / graphene AR glasses)
- G-AR-NS is treated as the **sensor/observation side** that will:
  - provide measured or simulated streams (signals, user context, sensor context)
  - map them to graph-AR sensor artifacts (future stage)

### PhysicalTemporal interface (KEM HIL)
- KEM HIL is treated as the **interface layer** between:
  - chrono-/microtubule temporal logic (temporal coherence, transitions)
  - and user-facing/physical interaction constraints

### How quantum bundle becomes part of TemporalMetrics
- Phase C’s `quantumPayload` is intended to map into the chrono stack as:
  - `quantumPayload.DeCogerencSignature` → `DeCogerencSignature`-like objects
  - `quantumPayload.TemporalTransitionMetrics` → `TemporalTransitionMetrics`-like objects
  - `quantumPayload.KEMContext` → the contextual `KEMContext` input for quantum filters
- The later implementation will replace placeholder fields with real mappings:
  - from TDA-informed suitability (Phase B) + flatness-KPI (Phase C) + NEMS (Phase A/B placeholder → future real terms)
  - into temporal transition expectations (chrono/microtubule layer).

**Key point:** Phase C standardizes the “materials → temporal metrics” handoff so the sensor and HIL layers can remain stable.

---

## Expected Data Flow (end-to-end scenario)
This is a single architectural end-to-end scenario that Phase C enables conceptually:

1) **lab load-2d-structures**
   - Input: JSON list of structure records (e.g., `structureId`, `latticeType`, `kagomeFlag`, optional provided fields)
   - Output: normalized JSON list:
     - `structureId`
     - `kagomeFlag`
     - optional `flatnessScoreApprox` (if provided)

2) **lab compute-flatness-kpi**
   - Input: normalized structure list
   - Output: `materials_lab.flatness-kpi.v0` JSON list
     - includes `flatnessScoreApprox` (deterministic stub today)
     - designed to be used as a selection/gating signal later

3) **lab export-quantum-bundle**
   - Inputs:
     - Phase B TDA JSON list (`materials_lab.tda.v0` items)
     - Phase A/B NEMS JSON items (placeholder today, future real NEMS)
     - Phase C flatness-KPI JSON list (`materials_lab.flatness-kpi.v0` items)
   - Output: a single JSON object:
     - `materials_lab.quantum-bundle.v0`
     - contains `quantumPayload` with placeholder sections:
       - `DeCogerencSignature` (stub shape today)
       - `TemporalTransitionMetrics` (stub shape today)
       - `KEMContext` (stub shape today)
   - This output is intentionally structured to be directly consumable by the downstream ATQEC/DeCogerenc/chrono pipeline.

4) **Downstream consumption in the ATQEC/DeCogerenc/chrono stack**
   - A future integration step will:
     - interpret `quantumPayload.*` as inputs to temporal evolution / coherence filter logic
     - convert the bundle into internal `TemporalMetrics` and microtubule-relevance signals
     - use `flatnessScoreApprox` as a gating prior for candidate temporal transitions
     - use DeCogerencSignature-like fields to seed temporal coherence bookkeeping

**Status:** architecture specification only. Phase C stubs fix contracts and wiring intent; no real temporal physics mapping is promised here yet.
