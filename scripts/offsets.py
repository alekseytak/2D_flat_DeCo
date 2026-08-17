#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Report absolute data offsets and file size for a GGUF."""
import sys, os
from gguf import GGUFReader

def main(path):
    r = GGUFReader(path)
    print("file_size =", os.path.getsize(path))
    print("byte_order =", r.byte_order)
    for i, t in enumerate(r.tensors[:5]):
        print(i, t.name, "off=", t.offset, "size=", t.tensor_size, "shape=", t.shape, "type=", t.tensor_type)
    print("...")
    if len(r.tensors) > 5:
        t = r.tensors[-1]
        print("last:", t.name, "off=", t.offset, "size=", t.tensor_size)
    # Noffset alignment: data section likely starts at alignment boundary

if __name__ == "__main__":
    main(sys.argv[1])