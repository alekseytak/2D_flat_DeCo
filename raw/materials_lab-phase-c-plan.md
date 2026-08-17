# materials-lab Phase C plan (planning-only, no code implemented yet)

## Target Use Cases
Phase C is intended to connect the materials lab pipeline to 2D-structure / flat-band discovery and then further bridge into DeCogerenc / ATQEC-style quantum metrics.

Planned capabilities (conceptual targets):
- **2D structure support**
  - ingest 2D structure records (e.g., `structureId`, latticeType, `kagomeFlag` and other topology/magnetic tags)
  - keep a clear, stable schema so downstream scoring can be deterministic and contract-valid
- **Flatness-aware NEMS**
  - produce/extend NEMS artifacts by combining:
    - the existing placeholder/real `S_flat`-like flatness inputs (once wired to the 2D sources)
    - TDA/Betti-derived topological suitability features (from Phase B artifacts)
    - a future `S_T2` coherence-time proxy (currently placeholder)
    - a future DeCogerenc/ATQEC-informed coherence/decogerence term (currently placeholder/mocked)
- **Bridge to chrono/ATQEC metrics**
  - forward “material signature” payloads into the KEM/Unda/ATQEC conceptual layer:
    - `DeCogerencSignature`-like structures
    - `TemporalTransitionMetrics`-like structures
    - a `KEMContext`-like payload that will be used as the input context for quantum filters

## Planned Commands (ideas / intents)
These commands are **not implemented yet** in Phase C, but they define the operational shape of the next integration step:

- `lab load-2d-structures`
  - Intent: load and normalize 2D structure records (IDs + minimal tags + flatness-related info if available).
  - Draft JSON intent (not final):
    - input: CSV/JSON with required identifiers and tags
    - output: normalized JSON objects (one per structure)

- `lab compute-flatness-kpi`
  - Intent: compute an initial **flatness KPI object** for each 2D structure.
  - Draft JSON intent (not final):
    - `specVersion`: something like `"materials_lab.flatness-kpi.v0"` (subject to later agreement)
    - fields: `structureId`, `flatnessScoreApprox`, `kagomeFlag`, `notes` (stub/inspired-by metrics)
  - The output will be designed to plug into Phase B-style NEMS scoring inputs.

- `lab export-quantum-bundle` (name TBD)
  - Intent: export a bundle that is ready for downstream ATQEC/KEM consumption.
  - Draft JSON intent (not final):
    - includes references to:
      - Phase B outputs (`materials_lab.tda.v0`-style TDA artifacts)
      - NEMS outputs (NEMS score items + metrics)
    - includes a placeholder “quantum payload” section that will later map to `DeCogerencSignature` / `TemporalTransitionMetrics` / `KEMContext`.

## Integration Points
How Phase C should use existing Phase B contracts and where outputs should go:

- **Use Phase B TDA contract as a topological feature source**
  - Phase C will treat `materials_lab.tda.v0` outputs as the canonical source for:
    - `betti_profile`
    - `betti_features`
    - `persistencePairs`
  - These will be consumed by the future “flatness-aware NEMS” computation layer.

- **Use Phase B NEMS artifacts as the scoring backbone**
  - Phase C extends the current placeholder NEMS logic by swapping in:
    - real `S_flat` inputs (once wired to 2D bandstructure sources)
    - a more meaningful `S_T2` term (stub → lookup/simulation later)
    - a DeCogerenc/ATQEC coherence/decogerence term (once the bridge is implemented)

- **Forward to DeCogerenc / TemporalTransition / KEMContext**
  - Phase C’s final exported “quantum bundle” is designed to carry:
    - per-structure/per-material signatures derived from NEMS + TDA + flatness KPI
    - a mapping layer to produce `DeCogerencSignature`-like objects
    - a mapping layer to produce `TemporalTransitionMetrics`-like objects
    - a `KEMContext`-like payload that downstream quantum filters will use

**Status:** planning-only. No Phase C commands or JSON schemas are guaranteed beyond the structural intents above.
