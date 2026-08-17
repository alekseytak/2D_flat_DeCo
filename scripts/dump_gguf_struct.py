#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Dump GGUF fields (name, type, shape of data) and tensor info for a GGUF file."""
import sys
from gguf import GGUFReader

def main(path):
    r = GGUFReader(path)
    print("byte_order:", r.byte_order, "alignment:", r.alignment)
    print("=== FIELDS ===")
    for name, f in r.fields.items():
        t0 = f.data.shape if hasattr(f, "data") else None
        # repr types
        try:
            ndim = None
        except Exception:
            ndim = None
        print(f"  {name}: parts={len(f.parts)}", end="")
        if hasattr(f, "data"):
            try:
                print(f"  data_shape={f.data.shape} dtype={f.data.dtype}", end="")
            except Exception as e:
                print(f"  data_ERR={e}", end="")
        print()
    print("=== TENSORS ===")
    for t in r.tensors:
        print(f"  {t.name}: type={t.tensor_type} shape={t.shape} "
              f"n= {t.n_elements} part_idx={t.part_idx} off={t.offset}")

if __name__ == "__main__":
    main(sys.argv[1])