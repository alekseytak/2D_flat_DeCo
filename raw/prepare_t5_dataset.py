"""
Convert kem_tda_instructions_all.jsonl to T5-compatible format.

T5 uses seq2seq format:
  input: "classify material 2dm-492"
  target: "flatness_score: 0.87, binary_flat: 1, hidden_sc: 1"

Output: data/tda_kem_t5_instructions.jsonl
"""

import json
from pathlib import Path

INPUT_PATH = Path("data/kem_tda_instructions_all.jsonl")
OUTPUT_PATH = Path("data/tda_kem_t5_instructions.jsonl")


def format_for_t5(record: dict) -> dict:
    """Convert KEM/TDA instruction to T5 seq2seq format."""
    instruction = record.get("instruction", "")
    input_text = record.get("input", "")
    output_text = record.get("output", "")
    task_type = record.get("task_type", "GENERAL")

    # Build T5 input prefix based on task type
    prefixes = {
        "EXPLAIN_DATA_STRUCTURE": "explain dataset",
        "EXPLAIN_TDA_FEATURES": "explain TDA features",
        "EXPLAIN_TDA_RESULTS": "explain results",
        "EXPLAIN_LOCAL_API": "explain API",
        "INTERPRET_SG127": "interpret space group",
        "CLASSIFY_MATERIAL": "classify material",
        "PREDICT_FLATNESS": "predict flatness",
        "SEARCH_SIMILAR": "search similar",
        "GENERAL": "answer",
    }

    prefix = prefixes.get(task_type, "answer")

    # Combine instruction + input for T5 input
    if input_text:
        t5_input = f"{prefix}: {instruction} | context: {input_text}"
    else:
        t5_input = f"{prefix}: {instruction}"

    # Use output as target
    t5_target = output_text

    return {
        "input": t5_input,
        "target": t5_target,
        "original_task_type": task_type,
    }


def main():
    print(f"Loading: {INPUT_PATH}")
    records = []
    with open(INPUT_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))

    print(f"Loaded {len(records)} records")

    t5_records = [format_for_t5(r) for r in records]

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        for rec in t5_records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    print(f"Saved T5-compatible dataset: {OUTPUT_PATH} ({len(t5_records)} records)")

    # Show sample
    print("\nSample record:")
    print(f"  INPUT: {t5_records[0]['input'][:100]}...")
    print(f"  TARGET: {t5_records[0]['target'][:100]}...")


if __name__ == "__main__":
    main()
