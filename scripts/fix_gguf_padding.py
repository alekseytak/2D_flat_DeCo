#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fix Gemma-3-270M TDA GGUF: append one zero row to token_embd.weight (262144 -> 262145)
and set gemma.vocab_size accordingly so newer llama.cpp accepts the model."""
import os
import sys
import numpy as np
from gguf import GGUFReader, GGUFWriter, GGUFValueType

EMBED_NAME = "token_embd.weight"


def _add_value(writer, name, f):
    vtype = f.types[0]
    if len(f.parts) == 1:
        val = f.parts[0]
        try:
            val = val.tolist()
        except Exception:
            pass
        if isinstance(val, list) and len(val) == 1:
            val = val[0]
        writer.add_key_value(name, val, vtype)
    else:
        vals = []
        for p in f.parts:
            try:
                vals.append(p.tolist())
            except Exception:
                vals.append(p)
        writer.add_key_value(name, vals, vtype, GGUFValueType.ARRAY)


def main(src, dst):
    print(f"Reading: {src}")
    reader = GGUFReader(src)

    try:
        n_tokens = len(reader.get_field("tokenizer.ggml.tokens").parts)
    except Exception:
        n_tokens = "?"
    print(f"  tokenizer.ggml.tokens = {n_tokens}")

    emb = next((t for t in reader.tensors if t.name == EMBED_NAME), None)
    if emb is None:
        print("ERROR: token_embd.weight not found", file=sys.stderr)
        sys.exit(1)

    emb_arr = np.asarray(emb.data)
    n_rows, hidden = emb_arr.shape
    print(f"  {EMBED_NAME} shape = {[n_rows, hidden]} -> target rows = {n_rows + 1}")

    arch = None
    try:
        arch = bytes(reader.get_field("general.architecture").parts[0].tolist()).decode()
    except Exception:
        pass

    writer = GGUFWriter(dst, arch)

    for name, f in reader.fields.items():
        if name == "GGUF" or name == "gemma.vocab_size":
            continue
        _add_value(writer, name, f)

    writer.add_key_value("gemma.vocab_size", n_rows + 1, GGUFValueType.UINT32)
    print(f"  set gemma.vocab_size = {n_rows + 1}")

    for t in reader.tensors:
        data = np.asarray(t.data)
        if t.name == EMBED_NAME:
            pad = np.zeros((1, hidden), dtype=data.dtype)
            data = np.concatenate([data, pad], axis=0)
            print(f"  patched {t.name}: {list(data.shape)}")
        writer.add_tensor(t.name, data, raw_dtype=getattr(t, "tensor_type", None))

    writer.write_header_to_file()
    writer.write_kv_data_to_file()
    writer.write_tensors_to_file()
    writer.close()
    print(f"Wrote: {dst} ({os.path.getsize(dst)} bytes)")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("usage: fix_gguf_padding.py SRC DST", file=sys.stderr)
        sys.exit(1)
    main(sys.argv[1], sys.argv[2])
