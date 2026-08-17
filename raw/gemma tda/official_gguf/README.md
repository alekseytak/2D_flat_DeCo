# Gemma-3-270M TDA Agent —官方 GGUF 工作流

## ✅ Что работает сейчас

| Компонент | Путь | Статус |
|-----------|------|--------|
| Официальный GGUF | `gemma tda/official_gguf/gemma-3-270m-it-Q4_K_M.gguf` (241 MB) | ✅ Загружен |
| Токенизатор | `gemma tda/official_gguf/tokenizer/` | ✅ Загружен |
| Инференс | `llama-server` порт 8080 | ✅ Протестирован |
| Скрипт теста | `scripts/test_gemma3_gguf.py` | ✅ Готов |

## Быстрый старт

### 1. Запустить сервер

```bash
cd "gemma tda/official_gguf"
/tmp/llama.cpp/build/bin/llama-server \
  --model gemma-3-270m-it-Q4_K_M.gguf \
  --port 8080 \
  --n-predict 128 \
  --threads 4
```

### 2. Протестировать

```bash
python scripts/test_gemma3_gguf.py
```

Или через curl:

```bash
curl http://127.0.0.1:8080/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gemma-3-270m-it-Q4_K_M.gguf",
    "messages": [{"role": "user", "content": "Explain H1 in TDA."}],
    "max_tokens": 120
  }'
```

## LoRA адаптер → GGUF (требует Colab/T4)

Текущий адаптер `gemma-3-tda-qlora-adapters/` обучен на `unsloth/gemma-3-270m-it`.
Чтобы применить его и получить дообученный GGUF:

```python
# В Colab T4
from unsloth import FastLanguageModel
from peft import PeftModel

BASE_MODEL = "unsloth/gemma-3-270m-it"
ADAPTER_PATH = "gemma-3-tda-qlora-adapters"

model, tokenizer = FastLanguageModel.from_pretrained(
    BASE_MODEL,
    max_seq_length=2048,
    dtype=None,
    load_in_4bit=True,
)

model = PeftModel.from_pretrained(model, ADAPTER_PATH)
model = model.merge_and_unload()

# Сохранить GGUF (работает в свежем unsloth)
model.save_pretrained_gguf(
    "gemma3_tda_finetuned",
    tokenizer=tokenizer,
    quantization_method=["q4_k_m", "q8_0"],
)
```

Загрузить готовый GGUF:
```bash
huggingface-cli upload <user>/gemma-3-270m-tda-qlora \
  gemma3_tda_finetuned/*.gguf \
  --repo-type model
```

## Почему старые GGUF не работали

Файлы `gemma3_tda_model_q4_k_m (2).gguf` и `(5).gguf` сконвертированы старой версией `convert_hf_to_gguf.py`, которая:
1. Неправильно обрабатывала `vocab_size` (262144 vs 262145)
2. Не поддерживала `Gemma3ForCausalLM` архитектуру

**Решение**: использовать официальные GGUF от `unsloth/gemma-3-270m-it-GGUF`.

## Производительность

| Метрика | Значение |
|---------|----------|
| Промпт скорость | ~17.8 t/s |
| Генерация | ~2.4 t/s |
| Задержка prompt | ~1.5 s (26 токенов) |
| Задержка генерации | ~33 s (79 токенов) |
| Память | ~500 MB (Q4_K_M) |

## Следующие шаги

1. [ ] Применить LoRA адаптер в Colab и загрузить дообученный GGUF
2. [ ] Протестировать дообученную модель на TDA-задачах
3. [ ] Интегрировать в `materials_lab_cli.py` как опциональный LLM-слой
