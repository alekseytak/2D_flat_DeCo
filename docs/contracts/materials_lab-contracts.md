# materials-lab JSON Contracts (current pipeline)

> Обновлено 2026-08-27. Ниже описаны фактические payloads текущего CLI и
> `run_full_pipeline()`. Старые имена `tda_backend`, `tdaSummary`,
> `betti_profile` и `betti_features` относятся к историческому Phase B export
> и не являются полями текущего pipeline envelope.

## 0) `run_full_pipeline()` / `lab run-tda` envelope — `materials_lab.tda.v0`

CLI `lab run-tda` записывает JSON-объект, а не список:

- `specVersion`: string, `materials_lab.tda.v0`
- `material_id`: string
- `geometry_mode`: string (`simple`, `montecarlo` или `ulam`)
- `n_points`: integer
- `backend`: string (`ripser_cpu`, `ripser_gpu`, `placeholder`)
- `tda_features`: list of TDA result objects (обычно один объект)
- `nems`: list of NEMS score objects
- `flatness_kpi`: list of `materials_lab.flatness-kpi.v0` objects
- `quantum_bundle`: `materials_lab.quantum-bundle.v0` object
- `errors`: `null` on success, otherwise `{message: string, traceback: string}`

Каждый объект `tda_features` содержит `specVersion`, `backend`,
`max_radius`, `max_dimension`, `pointsCount`, `betti0`, `betti1`, `betti2`,
`persistencePairs`, `bettiProfile` и `stableHoleFeatures`, плюс `material_id`.

Для прямого атомного режима (`--atomic-structure`) CLI пишет один TDA object
с `specVersion: materials_lab.tda.atomic.v0` и `backend: ripser_cpu_atomic`.
Это отдельный контракт и не меняет embedding-derived baseline.

## 1) `lab run-tda` Output Contract — `materials_lab.tda.v0`

### Example output JSON (single material item)
```json
{
  "specVersion": "materials_lab.tda.v0",
  "tda_backend": "placeholder",
  "tdaSummary": {
    "maxRadius": 1.0,
    "maxDimension": 2,
    "pointsCount": 64,
    "betti0": 0,
    "betti1": 1,
    "betti2": 0
  },
  "persistencePairs": [
    { "dim": 0, "birth": 0.0, "death": 0.3 },
    { "dim": 1, "birth": 0.1, "death": 0.9 }
  ],
  "betti_profile": {
    "0": [0, 1, 2],
    "1": [0, 0, 1],
    "2": [0, 0, 0]
  },
  "betti_features": {
    "beta1_occupancy": 0.33,
    "beta1_peakiness": 0.8
  },
  "material_id": "m_ok",
  "S_flat": 0.7,
  "source_db": "db"
}
```

### Top-level shape
- `lab run-tda` writes a **JSON list** (`[ {...}, {...} ]`), one item per material.

### Per-item required fields (types)
- `specVersion`: **string**, must equal **`"materials_lab.tda.v0"`**
- `tda_backend`: **string**, one of: `"placeholder"`, `"ripser"`
- `tdaSummary`: **object**
  - `maxRadius`: **number**
  - `maxDimension`: **integer**
  - `pointsCount`: **integer**
  - `betti0`: **integer**
  - `betti1`: **integer**
  - `betti2`: **integer**
- `persistencePairs`: **array** of objects
  - each pair has:
    - `dim`: **integer**
    - `birth`: **number**
    - `death`: **number**
- `betti_profile`: **object** (content depends on backend; must be JSON-serializable)
- `betti_features`: **object** (content depends on backend; must be JSON-serializable)
- `material_id`: **string**
- `source_db`: **string**
- `S_flat`: **number**

## 2) Backend semantics (placeholder vs ripser)

- `--tda-backend placeholder`
  - Deterministic placeholder pipeline using existing `unda_kem_materials_lab/tda/betti.py`
  - No external TDA dependency required
  - `persistencePairs`, `betti_profile`, `betti_features` are synthetic/deterministic but schema-valid

- `--tda-backend ripser`
  - Uses optional external dependency `ripser`
  - If `ripser` is installed: produces real persistence diagrams from `ripser`
  - If `ripser` is **not installed**: CLI must fail with a controlled, actionable error (non-zero exit code)

**Note:** `ripser` is an optional dependency for Phase B. Absence of the package must not corrupt output files; it should stop execution with a clear message.

## 3) Error-path expectations (contract-correct failures)

These are considered “contractually correct” error behaviors for Phase B:

### Contractly valid error cases
- **Malformed `z_M` in embeddings CSV/parquet**
  - Example: `z_M` is a non-parseable cell type
  - Expected: CLI exits **non-zero** and prints a clear message indicating parsing/loading failure

- **Empty dataset**
  - Expected: non-zero exit code with a message that embeddings dataset is empty

- **`ripser` backend selected but `ripser` not installed**
  - Expected:
    - non-zero exit code
    - clear message explaining that `ripser` must be installed or switch to `--tda-backend placeholder`

### Guarantees on failure mode
- No “half-written” / partially corrupted JSON outputs
- CLI must provide a **clear actionable error message**
- Exit code must be **non-zero** for the listed failures
