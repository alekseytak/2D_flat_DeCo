#!/usr/bin/env python3
"""
Deduplicate fine-tune dataset by instruction field.
Keeps the first occurrence of each unique instruction.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from collections import OrderedDict


def deduplicate(input_path: str, output_path: str) -> tuple[int, int]:
    """Deduplicate JSONL file by instruction field.

    Returns:
        (original_count, deduplicated_count)
    """
    seen_instructions = OrderedDict()

    with open(input_path, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as e:
                print(f"Warning: line {line_num}: JSON decode error: {e}")
                continue

            instruction = record.get('instruction', '').strip()
            if instruction in seen_instructions:
                # Duplicate found - skip
                print(f"  Duplicate at line {line_num}: {instruction[:80]}...")
                continue

            seen_instructions[instruction] = record

    # Write deduplicated records
    with open(output_path, 'w', encoding='utf-8') as f:
        for record in seen_instructions.values():
            f.write(json.dumps(record, ensure_ascii=False) + '\n')

    return len(seen_instructions) + sum(1 for _ in seen_instructions if False), len(seen_instructions)


def main():
    if len(sys.argv) < 3:
        print("Usage: python deduplicate_finetune_dataset.py <input.jsonl> <output.jsonl>")
        sys.exit(1)

    input_path = sys.argv[1]
    output_path = sys.argv[2]

    print(f"📥 Reading: {input_path}")
    original_count = 0
    with open(input_path, 'r', encoding='utf-8') as f:
        original_count = sum(1 for _ in f)

    print(f"   Original records: {original_count}")

    # Deduplicate
    unique_instructions = OrderedDict()
    with open(input_path, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as e:
                print(f"Warning: line {line_num}: JSON decode error: {e}")
                continue

            instruction = record.get('instruction', '').strip()
            if instruction in unique_instructions:
                print(f"  Skipping duplicate at line {line_num}: {instruction[:80]}...")
                continue

            unique_instructions[instruction] = record

    deduplicated_count = len(unique_instructions)

    # Write output
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        for record in unique_instructions.values():
            f.write(json.dumps(record, ensure_ascii=False) + '\n')

    print("\n✅ Deduplication complete:")
    print(f"   Original: {original_count}")
    print(f"   Unique:   {deduplicated_count}")
    print(f"   Removed:  {original_count - deduplicated_count} duplicates")
    print(f"   Output:   {output_path}")


if __name__ == "__main__":
    main()
