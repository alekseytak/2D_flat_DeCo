#!/bin/bash
# Запуск llama-server с дообученной Gemma-3-270M TDA моделью
# OpenAI-совместимый API на http://127.0.0.1:8080
set -e

# --- Конфигурация ---
MODEL_PATH="/Users/kovganovaekaterirna/2D_flat_DeCo/raw/gemma tda/official_gguf/gemma-3-270m-it-Q4_K_M.gguf"
PORT="${PORT:-8080}"

# llama-server бинарь (собран из исходников с GGML_BLAS=OFF для macOS 12)
LLAMA_SERVER="${LLAMA_SERVER:-/Users/kovganovaekaterirna/Downloads/llama-src/build/bin/llama-server}"
if [ ! -x "$LLAMA_SERVER" ] && command -v llama-server >/dev/null 2>&1; then
    LLAMA_SERVER="$(command -v llama-server)"
fi

if [ ! -f "$MODEL_PATH" ]; then
    echo "ОШИБКА: модель не найдена: $MODEL_PATH" >&2
    exit 1
fi

if [ ! -x "$LLAMA_SERVER" ]; then
    echo "ОШИБКА: llama-server не найден: $LLAMA_SERVER" >&2
    echo "Соберите его: cmake -B build -DGGML_BLAS=OFF && cmake --build build --target llama-server" >&2
    exit 1
fi

echo "Модель:   $MODEL_PATH"
echo "Сервер:   $LLAMA_SERVER"
echo "Порт:     $PORT"
echo "API:      http://127.0.0.1:$PORT/v1/chat/completions"
echo "------------------------------------------"

exec "$LLAMA_SERVER" \
    --model "$MODEL_PATH" \
    --port "$PORT" \
    --host 127.0.0.1 \
    --ctx-size 2048 \
    --threads 4 \
    --n-predict -1 \
    --parallel 1 \
    "$@"