# LiteRT-LM Migration Plan

## Цель

Создать нативную для LiteRT-LM модель, быстро дообучить на TDA/KEM домене и выдать `.litertlm` пакет для on-device inference (Android / edge).

## Текущий стек

- `gemma_3_edge_gallery/` — базовый Gemma-3-270M, конвертирован в `.safetensors` + `literlm_meta.json` (кастомный, не совместимый с Google LiteRT-LM).
- `gemma3_tda_model_q4_k_m (5).gguf` — GGUF битый (vocab mismatch 262145 vs 262144).
- `gemma-3-tda-qlora-adapters/` — LoRA адаптер, несовместим с TFLite runtime.

## Выбор архитектуры

| Модель | Params | TFLite-ready | Генеративная | Function calling | Вердикт |
|--------|--------|--------------|--------------|------------------|---------|
| **T5-small** | 60M | ✅ нативно | seq2seq | ✅ черезPrompt | **Выбрана как baseline** |
| MobileBERT | 25M | ✅ нативно | encoder only | ❌ | Не подходит |
| Gemma-2-270M | 270M | ⚠️ сложно | decoder | ✅ | Слишком сложная конвертация |
| SmolLM-135M | 135M | ❌ вручную | decoder | ✅ | Требует кастомной конвертации |
| **Qwen2.5-0.5B-Instruct** | 500M | ⚠️ есть скрипты | decoder | ✅ | Альтернатива, если нужна conversational |

**Рекомендация**: начать с **T5-small** + instruction-tuning. T5 seq2seq хорошо подходит для function calling / structured output, и Google официально поддерживает TFLite-конвертацию T5.

## План миграции

### Шаг 1: Подготовка dataset

Текущий `data/kem_tda_instructions_all.jsonl` (123 примера) покрывает:
- TDA (flat/non-flat, H0/H1/H2)
- KEM 4.x, ATQEC, DeCogerenc
- DQPT, Budanov octaves
- Ulam, Amplituhedron, TRM, Guppy
- Policy Matrix, Spacetime Limit, Registry

Для LiteRT-LM модели нужно переформатировать в **T5-совместимый формат**:

```json
{
  "input": "classify material 2dm-492",
  "target": "{\"material_id\":\"2dm-492\",\"flatness_score\":0.87375,\"hidden_sc_candidate\":1}"
}
```

### Шаг 2: Дообучение T5-small

```python
from transformers import T5ForConditionalGeneration, T5Tokenizer, TrainingArguments
from peft import LoraConfig, get_peft_model

BASE_MODEL = "google-t5/t5-small"

model = T5ForConditionalGeneration.from_pretrained(BASE_MODEL)
tokenizer = T5Tokenizer.from_pretrained(BASE_MODEL)

lora_config = LoraConfig(
    r=8,
    lora_alpha=32,
    target_modules=["q", "v", "k", "o", "wi", "wo"],
    lora_dropout=0.05,
    task_type="SEQ_2_SEQ_LM",
)

model = get_peft_model(model, lora_config)
model.print_trainable_parameters()
# Ожидаемо: ~1-2M trainable params из 60M
```

### Шаг 3: Конвертация в TFLite

```python
import torch
import tensorflow as tf

# 1. Загружаем дообученную PEFT модель
model = PeftModel.from_pretrained(base_model, adapter_path)
model = model.merge_and_unload()  # merge LoRA weights
model.eval()

# 2. Конвертируем в ONNX
torch.onnx.export(
    model,
    dummy_input,
    "tda_agent_t5.onnx",
    input_names=["input_ids", "attention_mask"],
    output_names=["logits"],
    dynamic_axes={"input_ids": {0: "batch", 1: "seq"}, "attention_mask": {0: "batch", 1: "seq"}},
)

# 3. ONNX -> TFLite
!onnx2tf -i tda_agent_t5.onnx -o tflite_model/ -oiqt

# 4. Собираем .litertlm через litert-lm-builder
from litert_lm_builder import LitertLmFileBuilder, Metadata, DType, TfLiteModelType

builder = LitertLmFileBuilder()
builder.add_system_metadata(Metadata(key="Model", value="tda-agent-t5-small", dtype=DType.STRING))
builder.add_tflite_model(
    tflite_model_path="tflite_model/model.tflite",
    model_type=TfLiteModelType.PREFILL_DECODE,
)
builder.add_sentencepiece_tokenizer(sp_tokenizer_path="tokenizer.spiece")
builder.build(open("tda_agent_t5.litertlm", "wb"))
```

### Шаг 4: Inference

```python
from litert_lm import LiteRtLmRuntime

runtime = LiteRtLmRuntime("tda_agent_t5.litertlm")

def classify_material(material_id: str) -> dict:
    prompt = f"classify material {material_id}"
    result = runtime.generate(prompt, max_new_tokens=128)
    return json.loads(result)
```

## Интеграция с текущим стеком

```
materials_lab_cli.py (Phase A-D)
        ↓ quantum-bundle
tda_local_api.py (RF + KNN)
        ↓
tda_agent_t5.litertlm (on-device inference)
        ↓
TDA/KEM ответы на естественном языке
```

## Следующие шаги

1. [ ] Подготовить T5-совместимый instruction dataset из `kem_tda_instructions_all.jsonl`
2. [ ] Дообучить T5-small на Colab/T4 (1-2 эпохи, ~30 мин)
3. [ ] Конвертировать в TFLite через ONNX
4. [ ] Собрать `.litertlm` пакет
5. [ ] Задеплоить на Android эмулятор / физическое устройство
