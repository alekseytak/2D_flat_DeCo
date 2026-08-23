# TDA Cache Migration Design

**Generated**: 2026-08-17
**Scope**: Design only. No migration executed. No CSV deleted.

---

## 1. Current State

| Property | Value |
|----------|-------|
| Format | CSV |
| File | `data/tda_6500/tda_6500_pivot.csv` |
| Size | 2.4 MB |
| Rows | 5,928 |
| Columns | 28 (21 float64, 4 int64, 3 object) |
| Schema | All scalar — no JSON/persistence pairs embedded |

### Cache API (in `tda/backend.py`)

| Function | Purpose |
|----------|---------|
| `_read_cache_rows(path)` | Read CSV → list of dicts |
| `_write_cache_rows(path, rows)` | Write list of dicts → CSV |
| `_find_cache_entry(path, material_id, ...)` | Lookup by material_id + geometry |
| `_append_cache_entry(path, material_id, ..., result)` | Append single row |
| `invalidate_cache(path, ...)` | Remove entries matching filters |

### Cache path resolution

```python
TDA_PIVOT_CACHE_PATH = os.environ.get(
    "TDA_PIVOT_CACHE_PATH",
    str(Path(__file__).resolve().parent.parent.parent / "data" / "tda_6500" / "tda_6500_pivot.csv"),
)
```

Priority: explicit env var → project-root-relative default. **No cwd dependency.** ✅

---

## 2. Schema Analysis

All 28 columns are scalar — no JSON fields, no persistence pairs, no `stableHoleFeatures`:

```
H0_count, H0_max_pers, H0_mean_pers, H0_sum_pers,
H0_longest_birth, H0_longest_death, H0_longest_pers,
H1_count, H1_max_pers, H1_mean_pers, H1_sum_pers,
H1_longest_birth, H1_longest_death, H1_longest_pers,
H2_count, H2_max_pers, H2_mean_pers, H2_sum_pers,
H2_longest_birth, H2_longest_death, H2_longest_pers,
material_id, source_db, s_flat, flatness_score,
binary_flat, space_group, formula
```

**Implication**: No JSON/persistence pairs to worry about. Migration is straightforward.

---

## 3. Storage Options Comparison

### Option A: SQLite

| Property | Value |
|----------|-------|
| Available | ✅ `sqlite3 3.50.4` (stdlib) |
| Read speed | Fast (indexed lookup) |
| Write speed | Fast (transactional) |
| Size | ~1 MB (smaller than CSV) |
| Query | SQL — `SELECT * WHERE material_id = ?` |
| Atomicity | ✅ Transactions |
| Concurrency | ✅ WAL mode |
| Risk | Low — stdlib, no external dependency |

### Option B: Parquet

| Property | Value |
|----------|-------|
| Available | ❌ `pyarrow` not installed |
| Read speed | Very fast (columnar) |
| Write speed | Fast |
| Size | ~0.5 MB (compressed) |
| Risk | **High** — requires `pyarrow` or `fastparquet` |

### Option C: Keep CSV (no migration)

| Property | Value |
|----------|-------|
| Available | ✅ Already working |
| Read speed | OK (pandas `read_csv`) |
| Write speed | OK |
| Size | 2.4 MB |
| Risk | None — no change |

---

## 4. Recommendation

**Option A: SQLite adapter with CSV fallback.**

### Rationale

1. `sqlite3` is stdlib — no new dependency
2. CSV is 2.4 MB, SQLite would be ~1 MB
3. SQL queries are faster than CSV row scanning
4. Transactions provide atomic writes
5. Fallback to CSV if SQLite file is missing/corrupt

### Adapter API

```python
class CacheStore:
    def read(self, path: str) -> List[Dict]: ...
    def write(self, path: str, rows: List[Dict]) -> None: ...
    def invalidate(self, path: str, **filters) -> int: ...
```

### File priority

1. Explicit `cache_path` argument
2. `.sqlite3` file if it exists
3. `.csv` file (fallback)

### Migration commands (opt-in)

```bash
# Convert CSV → SQLite
python -m unda_kem_materials_lab.tda.cache_store migrate \
    data/tda_6500/tda_6500_pivot.csv \
    data/tda_6500/tda_6500_pivot.sqlite3

# Rollback (delete SQLite, restore from CSV)
rm data/tda_6500/tda_6500_pivot.sqlite3
```

---

## 5. Test Fixtures

| Test | Expected |
|------|----------|
| Round-trip: write → read → compare | ✅ Persistence pairs unchanged |
| JSON fields stay readable | N/A (no JSON fields in current schema) |
| Fallback CSV works | ✅ Reads CSV when SQLite missing |
| Cache version/metadata correct | ✅ Stored in `__cache_meta` table |
| Empty cache → empty list | ✅ No crash |

---

## 6. Files Affected

| File | Change |
|------|--------|
| `unda_kem_materials_lab/tda/backend.py` | Add `CacheStore` import, use adapter in `_read_cache_rows`/`_write_cache_rows` |
| `unda_kem_materials_lab/tda/cache_store.py` | **New** — `CacheStore` class + `migrate` CLI |
| `tests/test_cache_store.py` | **New** — Round-trip, fallback, metadata tests |
| `data/tda_6500/tda_6500_pivot.csv` | **NOT modified** — migration is opt-in |

---

## 7. Rollback Plan

1. Delete `.sqlite3` file
2. CSV remains as source of truth
3. No data loss — CSV is never deleted during migration

---

## 8. Limitations

- `pyarrow` not installed — Parquet is NOT an option without new dependency
- Migration is opt-in — no automatic conversion
- Current CSV works fine — SQLite is an optimization, not a fix
