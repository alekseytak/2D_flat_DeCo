#!/usr/bin/env python3
"""
Fine-tune Dataset Validator for KEM/TDA JSONL dataset.

Validates:
- JSONL format
- Required fields: instruction, output, task_type
- Optional field: input
- Length limits (token estimates)
- Duplicate detection
- Train/validation split leakage check (no same material_id across splits)
- Schema compliance

Usage:
    python scripts/validate_finetune_dataset.py data/kem_tda_instructions_all.jsonl
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path


def estimate_tokens(text: str) -> int:
    """Rough token estimate: ~4 chars per token for mixed RU/EN."""
    return max(1, len(text) // 4)


def validate_record(record: dict, line_num: int) -> list[str]:
    """Validate a single record. Returns list of errors (empty if OK)."""
    errors = []

    # Required fields
    for field in ("instruction", "output", "task_type"):
        if field not in record:
            errors.append(f"line {line_num}: missing required field '{field}'")
        elif not isinstance(record[field], str):
            errors.append(f"line {line_num}: field '{field}' must be string")
        elif not record[field].strip():
            errors.append(f"line {line_num}: field '{field}' is empty")

    # Optional field
    if "input" in record and record["input"] is not None:
        if not isinstance(record["input"], str):
            errors.append(f"line {line_num}: field 'input' must be string or null")

    # Length checks (estimated tokens)
    if "instruction" in record:
        inst_tokens = estimate_tokens(record["instruction"])
        if inst_tokens > 1500:
            errors.append(
                f"line {line_num}: instruction too long (~{inst_tokens} tokens, max ~1500)"
            )

    if "output" in record:
        out_tokens = estimate_tokens(record["output"])
        if out_tokens > 1500:
            errors.append(
                f"line {line_num}: output too long (~{out_tokens} tokens, max ~1500)"
            )

    if "input" in record and record["input"]:
        in_tokens = estimate_tokens(record["input"])
        if in_tokens > 1500:
            errors.append(
                f"line {line_num}: input too long (~{in_tokens} tokens, max ~1500)"
            )

    return errors


def check_duplicates(records: list[dict]) -> list[str]:
    """Check for duplicate instructions."""
    seen = {}
    errors = []
    for i, rec in enumerate(records):
        inst = rec.get("instruction", "").strip()
        if inst in seen:
            errors.append(
                f"Duplicate instruction at lines {seen[inst] + 1} and {i + 1}: {inst[:80]}..."
            )
        else:
            seen[inst] = i
    return errors


def check_task_type_balance(records: list[dict]) -> dict[str, int]:
    """Return task_type counts."""
    return Counter(r.get("task_type", "UNKNOWN") for r in records)


def check_material_id_leakage(records: list[dict]) -> list[str]:
    """
    Check for potential material ID leakage across examples.
    Since we don't have explicit material_id field, we check for
    specific material IDs mentioned in instruction/input/output.
    """
    # Pattern for material IDs like "2dm-3", "mat-123", etc.
    import re

    pattern = re.compile(r"(?<![\w-])(2dm|mat|material)[-]?\d+(?![\w-])", re.IGNORECASE)

    material_ids = set()
    errors = []

    for i, rec in enumerate(records):
        text = " ".join(
            [
                rec.get("instruction", ""),
                rec.get("input", "") or "",
                rec.get("output", ""),
            ]
        )
        matches = pattern.findall(text)
        for m in matches:
            norm = m.lower().replace(" ", "-")
            if norm in material_ids:
                errors.append(
                    f"Potential material ID leakage: '{m}' appears in multiple examples (line {i + 1})"
                )
            material_ids.add(norm)

    return errors


def main():
    if len(sys.argv) < 2:
        print("Usage: python validate_finetune_dataset.py <path_to_jsonl>")
        sys.exit(1)

    path = Path(sys.argv[1])
    if not path.exists():
        print(f"Error: File not found: {path}")
        sys.exit(1)

    print(f"📥 Validating: {path}")
    print("=" * 60)

    # Load records
    records = []
    all_errors = []
    line_num = 0

    with open(path, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
                records.append(record)
                all_errors.extend(validate_record(record, line_num))
            except json.JSONDecodeError as e:
                all_errors.append(f"line {line_num}: JSON decode error: {e}")

    print(f"📊 Loaded {len(records)} records from {line_num} lines")

    # Duplicate check
    print("\n🔍 Checking duplicates...")
    dup_errors = check_duplicates(records)
    all_errors.extend(dup_errors)
    if dup_errors:
        print(f"  ❌ Found {len(dup_errors)} duplicates")
    else:
        print("  ✅ No duplicates")

    # Task type balance
    print("\n📊 Task type distribution:")
    task_counts = check_task_type_balance(records)
    for task, count in task_counts.most_common():
        pct = 100 * count / len(records)
        print(f"  {task}: {count} ({pct:.1f}%)")

    # Material ID leakage
    print("\n🔍 Checking material ID leakage...")
    leak_errors = check_material_id_leakage(records)
    all_errors.extend(leak_errors)
    if leak_errors:
        print(f"  ❌ Found {len(leak_errors)} potential leaks")
    else:
        print("  ✅ No material ID leakage detected")

    # Summary
    print("\n" + "=" * 60)
    print("📋 VALIDATION SUMMARY")
    print("=" * 60)

    if all_errors:
        print(f"\n❌ FAILED: {len(all_errors)} error(s):")
        for err in all_errors[:20]:  # Show first 20
            print(f"  - {err}")
        if len(all_errors) > 20:
            print(f"  ... and {len(all_errors) - 20} more errors")
        sys.exit(1)
    else:
        print("\n✅ ALL CHECKS PASSED")
        print(f"   Records: {len(records)}")
        print(f"   Task types: {len(task_counts)}")
        print(
            f"   Estimated tokens per example: ~{sum(estimate_tokens(r.get('instruction', '') + r.get('input', '') + r.get('output', '')) for r in records) // len(records)}"
        )
        sys.exit(0)


if __name__ == "__main__":
    main()
