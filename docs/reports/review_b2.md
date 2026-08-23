# B2 Review — Independent Code Review

**Generated**: 2026-08-17
**Scope**: Read-only. No code modified.
**Verdict**: **APPROVE** (with 1 P1 finding)

---

## 1. Single-material request does NOT process all materials

**Status**: ✅ PASS

```python
# pipeline.py:105-111
materials_input = [
    {
        "material_id": record.material_id,
        "source_db": record.source_db,
        "S_flat": record.s_flat,
    }
]
```

Only 1 item in `materials_input`. Verified via monkeypatch spy:
- Input size: **1**
- `material_id`: `2dm-3` (correct)
- `S_flat`: `0.84646` (real value from CSV)

---

## 2. `material_id` flow CLI/API/pipeline

**Status**: ✅ PASS

- CLI: `--material-id` is primary flag (line 83)
- `--input` is deprecated alias with warning (lines 91-93)
- Pipeline: `material_id` passed through to `run_full_pipeline(material_id=...)`
- API: `POST /v1/tda/pipeline` → `TdaPipelineResponse` includes `material_id`

---

## 3. Type compatibility with `TdaPipelineResponse`

**Status**: ✅ PASS

```python
class TdaPipelineResponse(BaseModel):
    specVersion: str
    material_id: str
    geometry_mode: str
    n_points: int
    backend: str
    tda_features: dict | list | None
    nems: list | None
    flatness_kpi: list | None
    quantum_bundle: dict | None
    errors: dict | None
```

All fields match pipeline output. `nems` is `list`, `flatness_kpi` is `list`.

---

## 4. NaN/None `S_flat` handling

**Status**: ❌ **FAIL — P1 Finding**

```python
# nems/scores.py:121
s_flat_arr = np.asarray([float(m.get("S_flat", 0.0)) for m in materials], dtype=float)
```

`float(None)` → `TypeError: float() argument must be a string or a real number, not 'NoneType'`
`float(float('nan'))` → works (NaN is a float), but downstream may produce NaN scores

**Impact**: Any material with missing `S_flat` crashes the entire pipeline.
**Recommendation**: Add explicit `None`/`NaN` handling — coerce to 0.0 with a warning, or raise a structured error.

---

## 5. `compute_all` default

**Status**: ✅ PASS

`compute_all: bool = False` — default is single-material mode. No accidental batch processing.

---

## 6. Batch mode memory

**Status**: ✅ PASS

`compute_all=True` creates list of 5,270 records — expected for batch mode. Not the default path.

---

## 7. Tests verify input size

**Status**: ✅ PASS

`tests/test_pipeline_critical_fix.py` includes `test_single_material_default` which verifies single-material mode returns 1 NEMS/KPI.

---

## Regression Risks

| Risk | Severity | Mitigation |
|------|----------|------------|
| `None`/`NaN` `S_flat` crash | **P1** | Needs fix in `nems/scores.py` |
| `compute_all` accidentally enabled | Low | Default is `False` |
| `material_id` lost in CLI→API chain | Low | Verified end-to-end |

---

## Required Actions

1. **P1**: Fix `None`/`NaN` `S_flat` handling in `nems/scores.py:121`
2. Add test: `None` `S_flat` → deterministic fallback, not crash
3. Add test: `NaN` `S_flat` → deterministic fallback, not NaN scores
