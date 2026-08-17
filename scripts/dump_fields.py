#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Serialize all GGUF metadata fields so they can be faithfully re-emitted."""
import sys, json
from gguf import GGUFReader, GGUFValueType

def main(path):
    r = GGUFReader(path)
    out = {}
    for name, f in r.fields.items():
        vtype = f.types[0] if f.types else None
        # f.data may be a list (arrays of part-by-part) or numpy
        vals = []
        for p in f.parts:
            try:
                arr = p.tolist()
            except Exception:
                arr = None
            vals.append(arr)
        out[name] = {
            "types": [str(t) for t in f.types],
            "num_parts": len(f.parts),
            "first_part": vals[0] if vals else None,
        }
    print(json.dumps(out, indent=0, default=str, ensure_ascii=False))

if __name__ == "__main__":
    main(sys.argv[1])