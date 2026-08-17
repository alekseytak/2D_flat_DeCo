#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Accurately report GGUF tokenizer token counts vs embedding rows."""
import sys
from gguf import GGUFReader

def main(path):
    r = GGUFReader(path)

    # token strings
    tf = r.get_field("tokenizer.ggml.tokens")
    tt = r.get_field("tokenizer.ggml.token_type")
    tm = r.get_field("tokenizer.ggml.merges")
    print("tokenizer.ggml.tokens len(parts) =", len(tf.parts))
    # count via numpy data if available
    try:
        print("tokens.data shape =", tf.data.shape, tf.data.dtype)
    except Exception as e:
        print("tokens.data err", e)
    try:
        print("token_type.data shape =", tt.data.shape, tt.data.dtype)
        import numpy as np
        vals = tt.data.reshape(-1)
        print("token_type total =", vals.size)
        print("token_type NORMAL(1) =", int((vals == 1).sum()),
              "UNKNOWN(0)=", int((vals == 0).sum()),
              "CONTROL(3)=", int((vals == 3).sum()),
              "USER_DEFINED(4)=", int((vals == 4).sum()),
              "USER_DEFINED_SYMBOL(6)=", int((vals == 6).sum()),
              "BYTE(7)=", int((vals == 7).sum()))
    except Exception as e:
        print("token_type err", e)
    try:
        print("merges.data shape =", tm.data.shape)
    except Exception as e:
        print("merges err", e)

    # embedding tensor rows
    for t in r.tensors:
        if t.name == "token_embd.weight":
            print("token_embd.weight shape =", t.shape, "rows(next[1]) =", t.shape[1])
        if t.name == "token_embd_norm_layer.weight":
            print("token_embd_norm_layer", t.shape)

if __name__ == "__main__":
    main(sys.argv[1])