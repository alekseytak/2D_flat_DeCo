#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Print gguf package version and key API surface."""
import gguf
from gguf import GGUFWriter, GGUFReader, GGUFValueType, GGMLQuantizationType

print("version:", getattr(gguf, "__version__", "?"))
print("Writer:", [m for m in dir(GGUFWriter) if not m.startswith("_")])
print("Reader:", [m for m in dir(GGUFReader) if not m.startswith("_")])
import gguf.gguf_writer as w
print("Writer module globals:", [n for n in dir(w) if "Writer" in n or "Tensor" in n])