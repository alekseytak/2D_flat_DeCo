# B2 Contract — `run_full_pipeline()` Single/Material Mode

**Generated**: 2026-08-17
**Scope**: Read-only. No code modified.
**Verified**: Code-level confirmation via monkeypatch spy.

---

## Current Signature

```python
def run_full_pipeline(
    material_id: str,
    geometry_mode: str = "montecarlo",
    n_points: int = 256,
    backend: str = "ripser_cpu",
    max_radius: float = 1.0,
    max_dimension: int = 2,
    tda_items: Optional[Sequence[Dict[str, Any]]] = None,
    nems_items: Optional[Sequence[Dict[str, Any]]] = None,
    kpi_items: Optional[Sequence[Dict[str, Any]]] = None,
    compute_all: bool = False,
) -> Dict[str, Any]
```

---

## Verified Behaviour

### Single-material mode (`compute_all=False`, default)

| Property | Value | Evidence |
|----------|-------|----------|
| `materials_input` size | **1** | Monkeypatch spy confirmed |
| `material_id` | `2dm-3` | Passes through correctly |
| `S_flat` source | `record.s_flat` from CSV | Real value `0.84646`, not stub |
| NEMS count | **1** | Only target material |
| KPI count | **1** | Only target material |
| Errors | `None` | Success path |

### Batch mode (`compute_all=True`)

| Property | Value |
|----------|-------|
| `materials_input` size | All records (5,270) |
| NEMS count | All materials |
| KPI count | All materials |

---

## Data Flow

```
CLI/API material_id
  → run_full_pipeline()
    → load_material_embeddings() → records (5,270)
    → find record by material_id
    → run_tda_backend(z_m=record.z_m, ...) → tda_features
    → compute_nems_for_all_materials(materials_input=[1 item])
    → compute_flatness_kpi_for_structures(structures_input=[1 item])
    → export_quantum_bundle(...) → quantum_bundle
    → return {specVersion, material_id, ..., tda_features, nems, flatness_kpi, quantum_bundle, errors}
```

---

## Invariants

1. **Single mode never processes all 5,270 materials** — `materials_input` is always `[1 item]`
2. **`S_flat` comes from CSV, not hash/stub** — verified `0.84646` for `2dm-3`
3. **`compute_all=False` is the default** — no accidental batch processing
4. **Unknown `material_id` raises `KeyError`** — caught and returned in `errors` dict
5. **Pre-computed items pass through** — `tda_items`/`nems_items`/`kpi_items` override computation

---

## Backward Compatibility

- All existing parameters preserved
- `compute_all` is opt-in (default `False`)
- Return dict shape unchanged
- CLI/API contracts unaffected

---

## Test Plan (Before/After)

| Test | Before | After |
|------|--------|-------|
| Single material_id → 1 NEMS/KPI | ✅ Pass | Must still pass |
| Single mode input size = 1 | ✅ Confirmed | Must still be 1 |
| Unknown material_id → predictable error | ✅ Pass | Must still pass |
| `S_flat` reaches NEMS | ✅ Confirmed (0.84646) | Must still reach |
| `compute_all=True` works separately | ✅ Pass | Must not break single mode |
