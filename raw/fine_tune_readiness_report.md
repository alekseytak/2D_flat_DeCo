# Fine-tune Readiness Report

**Project:** 2D_flat_DeCo — KEM/TDA Materials Lab
**Dataset:** `data/kem_tda_instructions_all.jsonl`
**Date:** 2026-08-23
**Target Model:** Qwen3-0.6B (QLoRA) → `.litertlm` export

---

## 1. Dataset Overview

| Metric | Value |
|--------|-------|
| **Total examples** | 123 |
| **Format** | JSONL (one instruction per line) |
| **Fields per record** | `instruction`, `input` (optional), `output`, `task_type` |
| **Language** | Russian (primary) + English (mixed) |
| **Avg instruction length** | ~120 chars |
| **Avg output length** | ~300 chars |
| **Max sequence length (est.)** | ~1500 tokens (Qwen3 chat template) |

---

## 2. Task Type Distribution

| Task Type | Count | % | Description |
|-----------|-------|---|-------------|
| `SUMMARIZE_TOPOLOGY_PAPER` | 17 | 13.8% | Summarize academic topology papers |
| `EXPLAIN_KEM_QEM_DECOG_SIMPLE` | 27 | 22.0% | Explain KEM/QEM/DeCoG concepts (simplified) |
| `EXPLAIN_TDA_RESULTS` | 8 | 6.5% | Interpret TDA pipeline results |
| `EXPLAIN_2D_TDA_SIMPLE` | 8 | 6.5% | Simple TDA explanations for 2D materials |
| `EXPLAIN_LOCAL_API` | 5 | 4.1% | Explain FastAPI/local endpoints |
| `EXPLAIN_KEM_QEM_DECOG` | 5 | 4.1% | Technical KEM/QEM/DeCoG explanations |
| `EXPLAIN_DATA_STRUCTURE` | 5 | 4.1% | Dataset/schema explanations |
| `SUMMARIZE_ACADEMIC_REPORT` | 4 | 3.3% | Summarize academic reports |
| `PLAN_TDA_EXPERIMENT` | 4 | 3.3% | Design TDA experiments |
| `COMPARE_TOPOLOGY_PAPER` | 10 | 8.1% | Compare topology papers |
| *Other (22 types, 1-3 each)* | 28 | 22.8% | Specialized/niche topics |

**Dominant themes:** KEM/QEM/DeCoG explanations (26%), paper summarization (22%), TDA results interpretation (6.5%)

---

## 3. Validation Results (Actual)

```
$ python scripts/validate_finetune_dataset.py data/kem_tda_instructions_all.jsonl

📊 Loaded 123 records from 123 lines
🔍 Checking duplicates...
  ❌ Found 13 duplicates
🔍 Checking material ID leakage...
  ❌ Found 1 potential leaks
```

### Issues Found

| Issue | Count | Severity | Assessment |
|-------|-------|----------|------------|
| **Duplicate instructions** | 13 pairs | ERROR | Exact string matches. Appear to be intentional variations (same instruction, different `input` context). Need manual review. |
| **`2dm` prefix leakage** | 1 | WARNING | False positive: "2dm" prefix only, not full material IDs (e.g., "2dm-3"). No actual IDs leaked. |

### Duplicate Pairs (lines)

| Line A | Line B | Instruction Prefix |
|--------|--------|-------------------|
| 32 | 56 | "Сравни в одном абзаце их S3-код и мой TDA-стек..." |
| 33 | 57 | "Объясни простым языком, что такое «топологический порядок»..." |
| 34 | 58 | "Сделай понятное описание процедуры 'coherent moving'..." |
| 35 | 59 | "Объясни разницу между 'магическими состояниями'..." |
| 36 | 60 | "Сделай академическое summary статьи Topologiia-materialy..." |
| 37 | 61 | "Поясни, как их тор и моя 3D-время-и-тoры связаны..." |
| 38 | 62 | "Сформулируй разницу между 'физическим' и 'вычислительным'..." |
| 39 | 63 | "Объясни, почему для меня важно сравнивать synthetic и real embeddings..." |
| 40 | 64 | "Опиши по-простому, что значит 'H2 не разделяет flat/non-flat'..." |
| 41 | 65 | "Опиши по-простому, что значит 'H2 не разделяет flat/non-flat' для скейтеров..." |
| 42 | 66 | "Сформулируй академически, как мой TDA-поисковик может быть..." |
| 43 | 67 | "Объясни, почему мне полезно иметь карманного LLM-агента..." |
| 81 | 111 | "Что такое Space of Histories и как оно связано с SimulationBundle?..." |

---

## 4. Schema Validation

| Check | Status | Details |
|-------|--------|---------|
| Valid JSONL | ✅ PASS | All 123 lines parse |
| All required fields present | ✅ PASS | No missing `instruction`/`output`/`task_type` |
| No duplicate instructions (exact) | ❌ FAIL | 13 exact duplicates found |
| Max length within limit (2048 tokens) | ✅ PASS | Estimated < 1500 tokens |
| Non-empty strings | ✅ PASS | All fields have content |
| UTF-8 encoding | ✅ PASS | Russian/English mixed |

---

## 5. Data Quality Issues

### Blocking (must fix before training)

| Issue | Count | Recommended Action |
|-------|-------|-------------------|
| Exact duplicate instructions | 13 | Deduplicate: keep one per unique instruction, merge `input` contexts if different |

### Warnings (review recommended)

| Issue | Count | Recommended Action |
|-------|-------|-------------------|
| Single-example task types | 22 types | Collect more data or merge into `OTHER` category |
| Mixed RU/EN language | ~30% EN | Verify tokenizer coverage for both |

---

## 6. Train/Validation Split Strategy

### Recommended Split (Stratified)

```python
# With current 123 examples, 37 task types
test_size = min(12, int(0.1 * 123))  # ~12 examples for val
seed = 42
```

| Split | Examples | Purpose |
|-------|----------|---------|
| Train | ~99 | Training (after dedup: ~86) |
| Validation | ~12 | Early stopping, HP tuning |
| Test (held-out) | ~12 | Final evaluation |

> **Critical:** With 37 task types and only 123 examples, stratification ensures each type appears in validation, but 22 types have only 1 example — they'll only be in train. Consider merging rare types before split.

---

## 7. Training Configuration (from Colab Notebook)

| Parameter | Value | Rationale |
|-----------|-------|-----------|
| Base model | `Qwen/Qwen3-0.6B` | Small, fast, good Russian support |
| Quantization | 4-bit NF4 (Unsloth) | Fits T4 16GB VRAM |
| LoRA rank (r) | 16 | Balance capacity/efficiency |
| LoRA alpha | 32 | Standard 2x rank |
| Target modules | All linear (q,k,v,o,gate,up,down) | Full coverage |
| Epochs | 3 | Small dataset, avoid overfit |
| Batch size | 4 | Memory constrained |
| Grad accum | 4 | Effective batch = 16 |
| Learning rate | 2e-4 | Standard for LoRA |
| Max seq length | 2048 | Covers all examples |
| Seed | 42 | Reproducibility |

---

## 8. Export Pipeline

```
QLoRA Adapter (PEFT)
    ↓ Merge with base (bf16)
Merged HF Model (~1.2 GB)
    ↓ litert-torch export_hf
.litertlm (~475 MB)
    ↓ Validate with litert-lm Python API
Ready for LiteRT-LM runtime
```

---

## 9. Readiness Verdict

| Criterion | Status | Notes |
|-----------|--------|-------|
| Dataset size | ⚠️ **MARGINAL** | 123 examples is small; recommend ≥500 for production |
| Schema validity | ✅ **PASS** | All records valid |
| Deduplication | ❌ **BLOCKER** | 13 exact duplicates must be resolved |
| Task diversity | ⚠️ **LIMITED** | 37 types, many with 1-3 examples |
| No leakage | ✅ **PASS** | Clean (false positive only) |
| Export pipeline tested | ✅ **PASS** | Colab notebook validates end-to-end |
| Tokenization check | ❌ **NOT DONE** | Need to verify Qwen3 vocab covers KEM terms |

---

## 10. Required Actions Before Training

### P0 (Blocking)
1. **Deduplicate dataset** — resolve 13 duplicate instruction pairs
2. **Verify tokenizer coverage** — test Qwen3 vocab on KEM/TDA/Chronon terminology

### P1 (High Priority)
3. **Expand dataset** to ≥500 examples (target 10-15 per task type)
4. **Merge rare task types** — combine single-example types into `OTHER`
5. **Create held-out test set** (10-15% stratified) for final evaluation

### P2 (Medium)
6. **Add per-task-type eval metrics** to training logging
7. **Document model card** with limitations, intended use, eval results

---

## 11. Validator Script

Location: `scripts/validate_finetune_dataset.py`

```bash
# Run validation (CI gate)
python scripts/validate_finetune_dataset.py data/kem_tda_instructions_all.jsonl
# Exit: 0 = pass, 1 = fail
```

---

## 12. Data Contract

See `docs/finetune_data_contract.md` for full schema, taxonomy, split strategy, and quality gates.

---

*Generated by Kilo — 2D_flat_DeCo fine-tune audit*
