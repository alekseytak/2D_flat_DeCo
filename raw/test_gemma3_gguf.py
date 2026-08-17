#!/usr/bin/env python3
"""
Test script for official Gemma-3-270M GGUF model.
Tests inference via llama-server OpenAI-compatible API.
"""

import json
import time
import urllib.request
import urllib.error

API_URL = "http://127.0.0.1:8080/v1/chat/completions"
MODEL_NAME = "gemma-3-270m-it-Q4_K_M.gguf"


def query(prompt: str, max_tokens: int = 120, temperature: float = 0.3) -> dict:
    payload = json.dumps({
        "model": MODEL_NAME,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": temperature,
    }).encode()

    req = urllib.request.Request(
        API_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    start = time.time()
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode())
    except urllib.error.URLError as e:
        return {"error": str(e)}

    elapsed = time.time() - start
    choice = data.get("choices", [{}])[0]
    usage = data.get("usage", {})

    return {
        "response": choice.get("message", {}).get("content", ""),
        "finish_reason": choice.get("finish_reason"),
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": usage.get("completion_tokens"),
        "elapsed_s": round(elapsed, 2),
    }


def main():
    print("=" * 60)
    print("Gemma-3-270M Official GGUF Test")
    print("=" * 60)

    tests = [
        "Explain what persistent homology H1 means in 2D materials analysis. One paragraph.",
        "What is topological flatness in the context of 2D materials?",
        "Classify material 2dm-492 (NbSe2) for flatness and superconductivity.",
    ]

    for i, prompt in enumerate(tests, 1):
        print(f"\n--- Test {i} ---")
        print(f"PROMPT: {prompt}")
        result = query(prompt)
        if "error" in result:
            print(f"ERROR: {result['error']}")
        else:
            print(f"RESPONSE: {result['response'][:200]}...")
            print(f"TOKENS: {result.get('prompt_tokens')} prompt, {result.get('completion_tokens')} completion")
            print(f"TIME: {result.get('elapsed_s')}s")


if __name__ == "__main__":
    main()
