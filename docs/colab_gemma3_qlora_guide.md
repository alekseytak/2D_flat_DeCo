# Gemma-3-270M QLoRA + GGUF Export — Инструкция для Colab

## 📋 Список файлов для загрузки в Google Drive

Перед запуском ноутбука `gemma3_tda_qlora_colab.ipynb` загрузите следующие файлы в Google Drive по пути `MyDrive/kem_tda/`.

### Обязательные файлы

| # | Файл (в репозитории) | Куда в Drive | Назначение |
|---|----------------------|--------------|-----------|
| 1 | `data/kem_tda_instructions_all.jsonl` | `MyDrive/kem_tda/data/` | Датасет для дообучения (123 инструкции по TDA/KEM) |

### Опциональные файлы (если уже есть адаптер)

| # | Файл (в репозитории) | Куда в Drive | Назначение |
|---|----------------------|--------------|-----------|
| 2 | `gemma-3-tda-qlora-adapters/adapter_config.json` | `MyDrive/kem_tda/adapters/gemma-3-tda-qlora/` | LoRA конфиг |
| 3 | `gemma-3-tda-qlora-adapters/adapter_model.safetensors` | `MyDrive/kem_tda/adapters/gemma-3-tda-qlora/` | LoRA веса |
| 4 | `gemma-3-tda-qlora-adapters/tokenizer.json` | `MyDrive/kem_tda/adapters/gemma-3-tda-qlora/` | Токенизатор |
| 5 | `gemma-3-tda-qlora-adapters/tokenizer_config.json` | `MyDrive/kem_tda/adapters/gemma-3-tda-qlora/` | Конфиг токенизатора |
| 6 | `gemma-3-tda-qlora-adapters/chat_template.jinja` | `MyDrive/kem_tda/adapters/gemma-3-tda-qlora/` | Chat template |
| 7 | `gemma-3-tda-qlora-adapters/README.md` | `MyDrive/kem_tda/adapters/gemma-3-tda-qlora/` | Описание адаптера |

### Итоговая структура Google Drive

```
MyDrive/
└── kem_tda/
    ├── data/
    │   └── kem_tda_instructions_all.jsonl          # ОБЯЗАТЕЛЬНО
    ├── adapters/
    │   └── gemma-3-tda-qlora/                       # ОПЦИОНАЛЬНО
    │       ├── adapter_config.json
    │       ├── adapter_model.safetensors
    │       ├── tokenizer.json
    │       ├── tokenizer_config.json
    │       └── chat_template.jinja
    └── outputs/
        ├── gemma-270m-qlora/                        # Создастся автоматически
        │   ├── checkpoint-xxx/
        │   └── adapter/                             # Финальный адаптер
        └── gguf/                                    # Создастся автоматически
            ├── gemma-3-tda-qlora-Q4_K_M.gguf       # Итоговый GGUF
            └── gemma-3-tda-qlora-Q8_0.gguf         # Итоговый GGUF (8-bit)
```

---

## 🚀 Пошаговая инструкция

### Шаг 1: Подготовка файлов

1. Откройте терминал в корне репозитория `2D_flat_DeCo`
2. Создайте папку `colab_upload`:
   ```bash
   mkdir -p colab_upload/kem_tda/data
   mkdir -p colab_upload/kem_tda/adapters/gemma-3-tda-qlora
   ```
3. Скопируйте файлы:
   ```bash
   # Обязательный датасет
   cp data/kem_tda_instructions_all.jsonl colab_upload/kem_tda/data/
   
   # Опциональный адаптер (если есть)
   cp gemma-3-tda-qlora-adapters/*.json colab_upload/kem_tda/adapters/gemma-3-tda-qlora/
   cp gemma-3-tda-qlora-adapters/*.safetensors colab_upload/kem_tda/adapters/gemma-3-tda-qlora/
   cp gemma-3-tda-qlora-adapters/*.jinja colab_upload/kem_tda/adapters/gemma-3-tda-qlora/
   ```

### Шаг 2: Загрузка в Google Drive

1. Откройте https://drive.google.com/drive/my-drive
2. Создайте папку `kem_tda` → внутри `data`, `adapters/gemma-3-tda-qlora`, `outputs`
3. Загрузите файлы из `colab_upload/kem_tda/` в соответствующие папки Drive

**Или через Colab:**
```python
from google.colab import drive
drive.mount('/content/drive')

# Скопировать из репозитория (если загрузили весь репозиторий в Drive)
!cp -r /content/drive/MyDrive/2D_flat_DeCo/data/kem_tda_instructions_all.jsonl /content/drive/MyDrive/kem_tda/data/
!cp -r /content/drive/MyDrive/2D_flat_DeCo/gemma-3-tda-qlora-adapters/* /content/drive/MyDrive/kem_tda/adapters/gemma-3-tda-qlora/
```

### Шаг 3: Запуск ноутбука

1. Откройте `gemma3_tda_qlora_colab.ipynb` в Colab
2. **Runtime → Change runtime type → Hardware accelerator: T4 GPU**
3. Запустите все ячейки последовательно

### Шаг 4: Мониторинг обучения

- Чекпойнты сохраняются в `MyDrive/kem_tda/outputs/gemma-270m-qlora/`
- Логи обучения доступны в выводе ячейки с `trainer.train()`
- Ожидаемое время: ~30-45 минут на 3 эпохи (T4)

### Шаг 5: Скачивание GGUF

После завершения обучения GGUF файлы будут в `MyDrive/kem_tda/outputs/gguf/`.

Скачать на локальный компьютер:
```python
from google.colab import files

# Скачать Q4_K_M (рекомендуется)
files.download('/content/drive/MyDrive/kem_tda/outputs/gguf/gemma-3-tda-qlora-Q4_K_M.gguf')

# Или Q8_0 (выше качество, больше размер)
files.download('/content/drive/MyDrive/kem_tda/outputs/gguf/gemma-3-tda-qlora-Q8_0.gguf')
```

---

## 🧪 Тестирование GGUF локально

После скачивания GGUF файла протестируйте его:

```bash
# Запустить сервер
/tmp/llama.cpp/build/bin/llama-server \
  --model gemma-3-tda-qlora-Q4_K_M.gguf \
  --port 8080 \
  --n-predict 128 \
  --threads 4

# Или через Python
python -c "
from llama_cpp import Llama
llm = Llama(model_path='gemma-3-tda-qlora-Q4_K_M.gguf', n_ctx=2048)
print(llm('Explain H1 in TDA in one sentence.', max_tokens=120))
"
```

---

## 📊 Ожидаемые результаты

| Метрика | Baseline (без LoRA) | С LoRA (3 эпохи) |
|---------|---------------------|------------------|
| Loss (train) | ~2.5 | ~1.2-1.5 |
| Loss (val) | ~2.5 | ~1.3-1.6 |
| Ответы на TDA вопросы | Не связаны с доменом | Используют термины TDA/KEM |
| GGUF размер (Q4_K_M) | — | ~260 MB |
| GGUF размер (Q8_0) | — | ~500 MB |

---

## ⚠️ Известные проблемы и решения

### 1. `NotImplementedError: Gemma3ForCausalLM`

**Причина**: Старая версия `unsloth-zoo` не поддерживает конвертацию Gemma-3 в GGUF.

**Решение**:
```python
!pip install --force-reinstall --no-deps unsloth unsloth-zoo
```

### 2. `CUDA out of memory`

**Решение**: Уменьшите `BATCH_SIZE` до 2 и увеличьте `GRADIENT_ACCUMULATION_STEPS` до 8.

### 3. GGUF не запоминает датасет

**Решение**: 
- Увеличьте `EPOCHS` до 5-7
- Увеличьте `LORA_R` до 32
- Добавьте больше данных в `kem_tda_instructions_all.jsonl`

### 4. Медленная генерация

**Решение**: Используйте `Q4_K_M` квантизацию (быстрее, чем `Q8_0`). На CPU генерация будет медленнее (~10-20 токенов/сек).

---

## 📚 Дополнительные ресурсы

- [Unsloth GGUF документация](https://docs.unsloth.ai/basics/running-and-saving-models/saving-to-gguf)
- [Gemma-3 модельная карта](https://huggingface.co/unsloth/gemma-3-270m-it-GGUF)
- [llama.cpp документация](https://github.com/ggerganov/llama.cpp)
- [PEFT/LoRA документация](https://huggingface.co/docs/peft)
