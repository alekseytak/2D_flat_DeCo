#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Report tensor data representation from GGUFReader (raw bytes availability)."""
import sys
from gguf import GGUFReader

def main(path):
    r = GGUFReader(path)
    for t in r.tensors:
        d = t.data
        if isinstance(d, list):
            desc = "list[%d]" % len(d)
        else:
            try:
                desc = "numpy shape=%s dtype=%s nbytes=%d" % (d.shape, d.dtype, d.nbytes)
            except Exception as e:
                desc = "other err=%s" % e
        print("%-32s type=%s off=%-10s size=%-10s %s" % (
            t.name, t.tensor_type, t.offset, t.tensor_size, desc))

if __name__ == "__main__":
    main(sys.argv[1])