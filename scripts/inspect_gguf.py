#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Inspect a GGUF file: metadata and tokenizer token count."""
import sys
from gguf import GGUFReader

def main(path):
    r = GGUFReader(path)
    print("=== ARCH / MODEL ===")
    for k in ["general.architecture", "general.name", "general.file_type",
              "general.size_label", "gemma.context_length", "gemma.embedding_length",
              "gemma.block_count", "gemma.vocab_size", "tokenizer.ggml.model",
              "tokenizer.ggml.padding_token_id", "tokenizer.ggml.eos_token_id"]:
        try:
            f = r.get_field(k)
            if f is not None:
                v = f.parts[-1].tolist()
                # decode bytes to str if needed
                print(f"  {k} = {v}")
        except Exception as e:
            print(f"  {k} ERR {e}")

    tf = r.get_field("tokenizer.ggml.tokens")
    if tf is not None:
        print(f"tokenizer.ggml.tokens count = {len(tf.parts)}")
    for k in ["tokenizer.ggml.token_type", "tokenizer.ggml.added_tokens"]:
        tf = r.get_field(k)
        if tf is not None:
            print(f"{k} count = {len(tf.parts)}")

    print("=== vocab metadata consistency ===")
    vs = None
    try:
        vs = r.get_field("gemma.vocab_size").parts[-1].tolist()
    except Exception:
        pass
    print(f"gemma.vocab_size = {vs}")

if __name__ == "__main__":
    main(sys.argv[1])