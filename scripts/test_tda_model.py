#!/usr/bin/env python3
"""
Тест дообученной Gemma-3-270M TDA модели через llama-server (OpenAI-совместимый API).
Запросы нацелены на поиск/классификацию топологических дефектов поверхности.

Запуск:
  python3 scripts/test_tda_model.py          # короткие тесты
  python3 scripts/test_tda_model.py --deep   # все тесты
"""

import argparse
import json
import sys
import time
import urllib.request
import urllib.error

API_URL = "http://127.0.0.1:8080/v1/chat/completions"
MODEL_NAME = "gemma-3-270m-it-Q4_K_M.gguf"


def query(prompt: str, max_tokens: int = 160, temperature: float = 0.3) -> dict:
    payload = json.dumps({
        "model": MODEL_NAME,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": temperature,
        "top_p": 0.9,
        "repeat_penalty": 1.1,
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


CORE_TESTS = [
    "What are topological defects in 2D materials surface?",
    "Explain persistent homology H1 in 2D material analysis in one paragraph.",
    "What is flatness_score and how is it computed?",
]

DEEP_TESTS = [
    "What are topological defects in 2D materials surface?",
    "Explain persistent homology H1 in 2D material analysis in one paragraph.",
    "What is flatness_score and how is it computed?",
    "Describe the KEM 4.x architecture and its link to the TDA search engine.",
    "Classify material 2dm-492 (NbSe2) for flatness and superconductivity.",
    "Explain to a skater friend what I do with TDA and materials in simple terms.",
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--deep", action="store_true", help="запустить все тесты")
    parser.add_argument("--max", type=int, default=160, help="max tokens")
    args = parser.parse_args()

    tests = DEEP_TESTS if args.deep else CORE_TESTS

    print("=" * 60)
    print("Gemma-3-270M TDA — проверка на дефекты поверхности")
    print(f"API: {API_URL}")
    print(f"Модель: {MODEL_NAME}")
    print("=" * 60)

    for i, prompt in enumerate(tests, 1):
        print(f"\n--- Тест {i}/{len(tests)} ---")
        print(f"ПРОМПТ: {prompt}")
        result = query(prompt, max_tokens=args.max)
        if "error" in result:
            print(f"ОШИБКА: {result['error']}")
        else:
            resp = result["response"]
            print(f"ОТВЕТ: {resp[:200]}{'...' if len(resp) > 200 else ''}")
            print(f"TOKENS: {result.get('prompt_tokens')} prompt, "
                  f"{result.get('completion_tokens')} completion")
            print(f"ВРЕМЯ: {result.get('elapsed_s')}s")


if __name__ == "__main__":
    main()