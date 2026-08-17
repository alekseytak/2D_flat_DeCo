#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Dump tensor info: name, shape, type, n_bytes, data_offset, and data_offset progression."""
import sys
from gguf import GGUFReader
from gguf.constants import GGMLQuantizationType

TMAP = {q.value: q.name for q in GGMLQuantizationType}

def main(path):
    r = GGUFReader(path)
    prev = None
    print("n_tensors =", len(r.tensors))
    for t in r.tensors:
        off = t.data_offset
        gap = (off - prev) if prev is not None else None
        tname = TMAP.get(int(t.tensor_type), str(t.tensor_type)) if not isinstance(t.tensor_type, str) else t.tensor_type
        print("type=%-6s off=%-12s gap=%-8s nbytes=%-10s name=%s" % (
            tname, off, gap, t.n_bytes, t.name))
        prev = off + t.n_bytes

if __name__ == "__main__":
    main(sys.argv[1])