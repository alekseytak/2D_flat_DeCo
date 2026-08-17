#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Full inventory of GGUF fields: name, gguf type, python type of value."""
import sys
from gguf import GGUFReader

def main(path):
    r = GGUFReader(path)
    print("magic/version ok, n_kv fields =", len(r.fields), "n_tensors =", len(r.tensors))
    for name, f in r.fields.items():
        t_str = ",".join(str(t) for t in f.types) if f.types else "?"
        v = None
        try:
            if len(f.parts) == 1:
                v = f.parts[0]
                if hasattr(v, "tolist"):
                    v = v.tolist()
        except Exception as e:
            v = "ERR:" + str(e)
        print("%-40s types=%-14s first=%r" % (name, t_str, v))

if __name__ == "__main__":
    main(sys.argv[1])