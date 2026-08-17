#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Probe ReaderTensor attributes and raw data access."""
import sys
from gguf import GGUFReader

def main(path):
    r = GGUFReader(path)
    t = r.tensors[0]
    print("ReaderTensor attrs:", [a for a in dir(t) if not a.startswith("_")])
    print("--- data type:", type(t.data))
    d = t.data
    if isinstance(d, list):
        print("list len", len(d))
        for i, x in enumerate(d[:3]):
            print("  [", i, "]", type(x))
            if hasattr(x, "shape"):
                print("    shape", x.shape, "dtype", x.dtype, "nbytes", x.nbytes)
    else:
        print("numpy shape", d.shape, "dtype", d.dtype, "nbytes", d.nbytes)
    print("--- first tensor name", t.name)

if __name__ == "__main__":
    main(sys.argv[1])