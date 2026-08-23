# S_flat Normalization Design

**Generated**: 2026-08-17
**Scope**: Read-only analysis. No code modified.

---

## 1. S_flat Distribution (from `data/stable/tda_6500_materials_with_hidden_sc.csv`)

| Stat | Value |
|------|-------|
| Count | 5,270 |
| NaN | **0** |
| < 0 | **0** |
| > 1 | **0** |
| Min | 0.0076291 |
| Max | 0.99993 |
| Q25 | 0.2229625 |
| Median | 0.56353 |
| Q75 | 0.904005 |

**S_flat is already in [0,1]** — no normalization needed for correctness.

---

## 2. Current Normalization Modes (from `nems/scores.py`)

### Mode 1: `assume_s_flat_scaled_01=True` (DEFAULT, RECOMMENDED)

```python
s_flat_scaled = np.clip(s_flat_arr, 0.0, 1.0)
```

**Stability**: ✅ Adding extreme materials does NOT change existing scores.
**Verified**: diff = 0.0000000000 for all 3 test materials.

### Mode 2: Fixed global min/max

```python
s_flat_scaled = (s_flat - global_min) / (global_max - global_min)
```

**Stability**: ✅ Stable if min/max are fixed constants.
**Risk**: Requires careful versioning of min/max values.

### Mode 3: Legacy (`assume_s_flat_scaled_01=False`, `global_s_flat_min=None`)

```python
s_flat_scaled = _normalize_1d(s_flat_arr)  # min-max on current batch
```

**Stability**: ❌ **UNSTABLE** — adding an extreme material changes all existing scores.
**Verified**: material `b` score changed from 0.225 → 0.180 when `S_flat=0.99999` added.

---

## 3. Recommendation

**Use Mode 1 (default)** — `assume_s_flat_scaled_01=True`.

### Rationale

1. S_flat is already in [0,1] — no transformation needed
2. Adding materials never changes existing scores
3. Deterministic and simple
4. Already the default in `compute_nems_for_all_materials()`

### If normalization is ever needed

Use Mode 2 with **versioned** min/max constants, documented in `docs/nems_normalization.md`.

---

## 4. Edge Cases

| Input | Current Behaviour | Recommended |
|-------|------------------|-------------|
| `None` | ❌ `TypeError: float() argument must be...` | Coerce to 0.0 with warning |
| `NaN` | Works but propagates NaN | Coerce to 0.0 with warning |
| `< 0` | Clipped to 0.0 | Keep clip |
| `> 1` | Clipped to 1.0 | Keep clip |

---

## 5. Files Affected

| File | Change Needed |
|------|--------------|
| `unda_kem_materials_lab/nems/scores.py:121` | Add `None`/`NaN` handling |
| `tests/test_atqec_bridge.py` | Add NaN/None edge case tests |

---

## 6. Test Plan

| Test | Expected |
|------|----------|
| Same S_flat → same scores regardless of batch | ✅ Already passes (Mode 1) |
| `None` S_flat → deterministic fallback | ❌ Currently crashes |
| `NaN` S_flat → deterministic fallback | ❌ Currently propagates NaN |
| Boundary values (0, 1) | ✅ Clipped correctly |
