# Fine-tune Data Contract

**Project:** 2D_flat_DeCo — KEM/TDA Materials Lab
**Dataset:** `data/kem_tda_instructions_all.jsonl`
**Version:** 1.0
**Date:** 2026-08-23

---

## 1. Schema Definition

### Record Structure (JSONL, one per line)

```json
{
  "instruction": "string (required, non-empty)",
  "input": "string (optional, may be null/empty)",
  "output": "string (required, non-empty)",
  "task_type": "string (required, categorical)"
}
```

### Field Specifications

| Field | Type | Required | Max Tokens (est.) | Description |
|-------|------|----------|-------------------|-------------|
| `instruction` | string | ✅ | ~500 | User prompt/question |
| `input` | string/null | ❌ | ~500 | Context, data, or additional info |
| `output` | string | ✅ | ~1000 | Expected model response |
| `task_type` | string | ✅ | — | Categorical label (see §3) |

---

## 2. Validation Rules

| Rule | Severity | Check |
|------|----------|-------|
| Valid JSONL | ERROR | Each line parses as JSON |
| Required fields present | ERROR | `instruction`, `output`, `task_type` exist |
| Non-empty strings | ERROR | Required fields not blank |
| Instruction length | WARNING | ≤ 1500 estimated tokens |
| Output length | WARNING | ≤ 1500 estimated tokens |
| Input length | WARNING | ≤ 1500 estimated tokens |
| No duplicate instructions | ERROR | Exact string match |
| No material ID leakage | WARNING | No `2dm-XXX`, `mat-XXX` patterns across records |
| UTF-8 encoding | ERROR | File reads without errors |

---

## 3. Task Type Taxonomy (v1.0)

| Task Type | Category | Description | Min Examples |
|-----------|----------|-------------|--------------|
| `EXPLAIN_DATA_STRUCTURE` | Core | Dataset/schema explanations | 10 |
| `EXPLAIN_TDA_FEATURES` | Core | TDA feature meanings | 10 |
| `EXPLAIN_TDA_RESULTS` | Core | Pipeline output interpretation | 10 |
| `EXPLAIN_LOCAL_API` | Core | FastAPI/CLI usage | 10 |
| `EXPLAIN_KEM_QEM_DECOG` | KEM | KEM/QEM/DeCoG concepts | 15 |
| `EXPLAIN_KEM_QEM_DECOG_SIMPLE` | KEM | Simplified KEM explanations | 15 |
| `EXPLAIN_2D_TDA_SIMPLE` | Core | Introductory TDA for 2D materials | 10 |
| `SUMMARIZE_TOPOLOGY_PAPER` | Research | Academic paper summaries | 10 |
| `SUMMARIZE_ACADEMIC_REPORT` | Research | Report summarization | 5 |
| `SUMMARIZE_ACADEMIC_AUDIT` | Research | Audit document summaries | 5 |
| `COMPARE_TOPOLOGY_PAPER` | Research | Cross-paper comparisons | 10 |
| `COMPARE_KEM_VERSIONS` | KEM | Version comparisons | 5 |
| `PLAN_TDA_EXPERIMENT` | Research | Experiment design | 5 |
| `INTERPRET_SG127` | Core | Space group 127 interpretation | 5 |
| `INTERPRET_TDA_FEATURES` | Core | Feature interpretation | 5 |
| `DEBUG_TDA_PIPELINE` | Core | Pipeline debugging | 3 |
| `EXPLAIN_CHRONON_TDA_NV` | Chronon | Chronon-TDA link (NV) | 3 |
| `EXPLAIN_QFI_PLATEAUS` | Physics | Quantum Fisher plateaus | 3 |
| `EXPLAIN_SPACETIME_LIMIT` | Physics | Spacetime limits | 3 |
| `EXPLAIN_POLICY_MATRIX` | Governance | Policy matrix | 3 |
| `EXPLAIN_TRM_SWARM` | Research | TRM swarm | 3 |
| `EXPLAIN_DECOG_KEM_INTEGRATION` | KEM | DeCoG-KEM integration | 3 |
| `EXPLAIN_DQPT_NONHERMITIAN` | Physics | DQPT non-Hermitian | 3 |
| `EXPLAIN_ULAM_AUTOMATA` | Math | Ulam automata | 3 |
| `EXPLAIN_AMPLITUHEDRON` | Physics | Amplituhedron | 3 |
| `EXPLAIN_BUDANOV_OCTAVES` | Physics | Budanov octaves | 3 |
| `EXPLAIN_GUPPY` | Tooling | Guppy tool | 3 |
| `EXPLAIN_LOCAL_ONLINE_KEM` | KEM | Local vs online KEM | 3 |
| `EXPLAIN_QUANTUM_TEMPORAL_GOVERNANCE` | Governance | Quantum temporal | 3 |
| `EXPLAIN_TEMPORAL_METRICS_MAPPING` | Research | Temporal metrics | 3 |
| `EXPLAIN_SPACE_OF_HISTORIES` | Theory | Space of histories | 3 |
| `EXPLAIN_DYMKA_MACHINE` | Tooling | Dymka machine | 3 |
| `EXPLAIN_EMOTIONAL_AUDIT_TDA` | Novelty | Emotional audit | 3 |
| `EXPLAIN_KEM_REGISTRY_WRITER_GATEWAY` | KEM | Registry/writer gateway | 3 |

---

## 4. Tokenization Requirements

- **Target tokenizer:** Qwen3 (`Qwen/Qwen3-0.6B`)
- **Max sequence length:** 2048 tokens
- **Chat template:** Qwen3 standard (apply_chat_template)
- **Special tokens:** `<|im_start|>`, `<|im_end|>`, `<|im_sep|>`

### Token Coverage Check (Pre-training)

Run before training:
```python
from transformers import AutoTokenizer
tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen3-0.6B")
# Check coverage of KEM/TDA/Chronon terminology
terms = ["KEM", "QEM", "DeCoG", "chronon", "TDA", "persistence", "Betti", "ripser", "flatness", "sublattice", "space group", "2DMatPedia", "CrystalNNFingerprint"]
for t in terms:
    tokens = tokenizer.tokenize(t)
    print(f"{t}: {tokens} (ids: {[tokenizer.convert_tokens_to_ids(x) for x in tokens]})")
```

---

## 5. Train/Validation/Test Split

### Strategy: Stratified by `task_type`

```python
from datasets import Dataset
from sklearn.model_selection import train_test_split

dataset = Dataset.from_json("data/kem_tda_instructions_all.jsonl")
# Stratify ensuring each task_type appears in val
train_val, test = train_test_split(dataset, test_size=0.1, stratify=dataset["task_type"], random_state=42)
train, val = train_test_split(train_val, test_size=0.1, stratify=train_val["task_type"], random_state=42)
```

### Split Sizes (for 123 examples)

| Split | Size | Purpose |
|-------|------|---------|
| Train | ~99 | Training |
| Validation | ~12 | Early stopping, HP tuning |
| Test | ~12 | Final evaluation (held-out) |

> **Note:** With 37 task types and 123 examples, some rare types (1 example) will only appear in train. Consider merging rare types or collecting more data.

---

## 6. Data Quality Gates

| Gate | Threshold | Action if Failed |
|------|-----------|------------------|
| Duplicate rate | < 1% | Block training |
| Material ID leakage | 0 | Block training |
| Required field completeness | 100% | Block training |
| Min examples per task_type (train) | ≥ 3 | Warning |
| Max token length (95th percentile) | < 1800 | Warning |

---

## 7. Validator Script

Location: `scripts/validate_finetune_dataset.py`

```bash
# Run validation
python scripts/validate_finetune_dataset.py data/kem_tda_instructions_all.jsonl

# Exit codes:
# 0 = all checks passed
# 1 = validation errors found
```

### CI Integration

```yaml
# .github/workflows/validate-finetune-data.yml
- name: Validate fine-tune dataset
  run: python scripts/validate_finetune_dataset.py data/kem_tda_instructions_all.jsonl
```

---

## 8. Known Issues (v1.0)

| Issue | Count | Resolution |
|-------|-------|------------|
| Duplicate instructions | 13 pairs | Review: appear to be intentional variations with different `input` context |
| `2dm` prefix leakage | 1 | False positive: "2dm" prefix only, not full material IDs |
| Single-example task types | 22 | Collect more data or merge into `OTHER` category |
| Mixed RU/EN language | ~30% EN | Ensure tokenizer covers both |

---

## 9. Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-08-23 | Initial contract based on 123-example dataset |

---

*Generated by Kilo — 2D_flat_DeCo fine-tune data contract*
