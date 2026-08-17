# materials_lab-test-strategy.md

## 1. Test scope (what we test)
### A) CLI commands (via `materials_lab_cli.py`)
We run these CLI entrypoints end-to-end (process + IO + JSON shape):

- Phase A / embeddings wrapper:
  - `lab compute-embeddings`
- Phase A / TDA placeholder:
  - `lab run-tda`
- Phase A / NEMS placeholder:
  - `lab compute-nems`
- Phase A / exports:
  - `export-json`
- Phase C (quantum bundle integration):
  - `export-quantum-bundle` (wrapper consuming TDA + NEMS + flatness KPI)

### B) Backend functions
We also sanity-check backend functions at unit level (direct Python calls), focusing on contract stability and deterministic behavior:

- TDA backend:
  - `run_tda_backend(points, max_radius, max_dimension)` (or current stub interface)
- Flatness KPI (Phase C stub — hash-based deterministic approximation, NOT a physical model):
  - `compute_flatness_kpi` / `compute_flatness_kpi_for_structures` (Phase C)
- Quantum bundle builder/exporter:
  - `build_quantum_bundle(...)`
  - `export_quantum_bundle(...)`

### C) Smoke orchestration scripts (regression-friendly)
- `run_smoke_phase_b.py`
- `run_smoke_phase_c.py`
- `run_smoke_phase_d.py` (includes geometry modes: simple, montecarlo, ulam + full pipeline)

---

## 2. Types of testing
### 1) Smoke (already present)
- Phase A/B/C happy-path flows:
  - CLI executes successfully
  - outputs are valid JSON
  - key contract fields exist

Existing smoke scripts are treated as “minimum acceptance”.
They are mandatory before any merge or bigger refactor.

### 2) Negative / robustness (partially done; expand next)
Focus: “bad inputs must fail gracefully” and must not emit half-broken JSON.

Planned/extended negative cases:
- CLI argument validation:
  - missing required flags (already partially covered)
- Bad JSON / wrong JSON shape:
  - top-level not list when list is required
  - missing required nested keys
- Empty inputs:
  - empty `flatness_kpi_items` (quantum bundle must refuse / error)
  - empty `nems_items`
- Missing or malformed numeric fields:
  - absent `bandwidthApprox` / `dosPeakApprox`
  - non-numeric values where numbers are required
- Contract drift checks:
  - wrong `specVersion` must produce clear error text

### 3) Regression (mandatory after changes)
Regression test rule:
- After any change to:
  - TDA backend contract,
  - Phase C scoring logic,
  - quantum bundle exporter,
  - CLI wrappers,
  - **Phase D geometry modes / ripser backend**,
   
Run **all** smoke scripts:
- `python run_smoke_phase_b.py`
- `python run_smoke_phase_c.py`
- `python run_smoke_phase_d.py`

Reason: Phase B/C/D outputs interact through stable JSON contracts. A change in Phase D geometry or backend often impacts export- and bridge-level expectations.

---

## 3. Test process (cycle)
Use the following cycle as a standard workflow:

1. **Make a code change**
2. **Run smoke suite**
   - `python run_smoke_phase_b.py`
   - `python run_smoke_phase_c.py`
3. **Observe results**
   - if any smoke fails: revert/repair until OK
4. **Update documentation of what changed**
   - if a contract field changes, update the relevant contract MD
5. **Fix + commit**
   - commit only after smoke status is green
6. **Record status in the commit message**
   - include: `smoke-b: OK`, `smoke-c: OK` (example)

This keeps the “what is safe right now” state traceable by git history.

---

## 4. Contracts-driven expectations
Test assertions should remain contract-centric:

- Always verify `specVersion` values.
- Always verify required nested keys.
- Always verify CLI success/failure is controlled:
  - non-zero exit code on invalid input
  - no corrupted/partial output JSON

---

## 5. Future work (planned extensions)
### 1) More full JSON-contract tests
Extend beyond smoke checks:
- validate entire JSON schema (fields + types + required arrays)
- enforce allowed ranges where applicable (e.g. [0,1] for approximate scores)

### 2) Property-based tests for TDA stability (when real backend exists)
For a real TDA backend (ripser/giotto-tda/gudhi), add property-based testing:
- small perturbations / noise in `points`
- stability of Betti profiles or diagram summaries
- “no catastrophic output changes” constraints

This will be added after we finalize the TDA output contract stable fields.

### 3) More granular unit tests for KPI math
- deterministic scoring invariants
- edge-case numeric handling
- monotonicity sanity checks (if thresholds are introduced)

---

## 6. Definition of Done (DoD) for Phase development
- Phase A/B/C/D smoke scripts pass
- Negative tests cover at least one representative robustness class per critical endpoint
- Regression rule is respected:
  - any Phase B/C/D contract change triggers all smoke runs
