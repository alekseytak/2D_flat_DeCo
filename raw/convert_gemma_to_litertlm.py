"""
Convert Gemma-3 TDA LoRA adapters to LiteRT-LM compatible format.

Target: T5-small (60M params) with LoRA adapters for TDA/KEM domain.

Steps:
1. Load base Gemma-3-270M + LoRA adapters
2. Merge LoRA weights into base model
3. Convert to ONNX
4. Convert ONNX -> TFLite
5. Package as .litertlm

Note: This is a scaffold for future implementation.
Current blocker: Gemma-3 uses sliding attention which is not directly
convertible to TFLite without custom ops.
"""

import json
import shutil
import subprocess
from pathlib import Path

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

BASE_MODEL = "unsloth/gemma-3-270m-it"
ADAPTER_PATH = "gemma-3-tda-qlora-adapters"
OUTPUT_DIR = Path("litertlm_export")


def load_and_merge():
    """Load base model + LoRA adapters and merge weights."""
    print(f"Loading base model: {BASE_MODEL}")
    model = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL,
        torch_dtype=torch.bfloat16,
        device_map="cpu",
        attn_implementation="eager",
    )
    model = PeftModel.from_pretrained(model, ADAPTER_PATH)
    print(f"Merging LoRA weights...")
    model = model.merge_and_unload()
    model.eval()
    return model


def export_to_onnx(model, tokenizer, output_path: Path):
    """Export model to ONNX format."""
    print(f"Exporting to ONNX: {output_path}")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    dummy_input = tokenizer("classify material 2dm-492", return_tensors="pt")
    dummy_input = {k: v.to("cpu") for k, v in dummy_input.items()}

    torch.onnx.export(
        model,
        (dummy_input["input_ids"], dummy_input["attention_mask"]),
        str(output_path),
        input_names=["input_ids", "attention_mask"],
        output_names=["logits"],
        dynamic_axes={
            "input_ids": {0: "batch", 1: "seq"},
            "attention_mask": {0: "batch", 1: "seq"},
        },
        opset_version=17,
    )
    print(f"ONNX export complete: {output_path}")


def convert_onnx_to_tflite(onnx_path: Path, output_path: Path):
    """Convert ONNX to TFLite using onnx2tf."""
    print(f"Converting ONNX -> TFLite: {output_path}")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Requires: pip install onnx2tf
    subprocess.run(
        ["onnx2tf", "-i", str(onnx_path), "-o", str(output_path.parent), "-oiqt"],
        check=True,
    )
    print(f"TFLite conversion complete: {output_path}")


def package_litertlm(tflite_path: Path, tokenizer, output_path: Path):
    """Package TFLite model + tokenizer as .litertlm."""
    print(f"Packaging .litertlm: {output_path}")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Save tokenizer as SentencePiece
    sp_path = OUTPUT_DIR / "tokenizer.spiece"
    tokenizer.save_pretrained(OUTPUT_DIR / "tokenizer")

    # Build .litertlm using litert-lm-builder
    # Requires: pip install litert-lm-builder
    try:
        from litert_lm_builder import LitertLmFileBuilder, Metadata, DType, TfLiteModelType

        builder = LitertLmFileBuilder()
        builder.add_system_metadata(Metadata(key="Model", value="gemma-3-tda-qlora", dtype=DType.STRING))
        builder.add_tflite_model(
            tflite_model_path=str(tflite_path),
            model_type=TfLiteModelType.PREFILL_DECODE,
        )
        builder.add_sentencepiece_tokenizer(sp_tokenizer_path=str(sp_path))
        builder.build(open(str(output_path), "wb"))
        print(f".litertlm packaged: {output_path}")
    except ImportError:
        print("litert-lm-builder not installed. Install with: pip install litert-lm-builder")
        print("Creating placeholder .litertlm manifest instead.")
        manifest = {
            "model": "gemma-3-tda-qlora",
            "tflite_path": str(tflite_path),
            "tokenizer_path": str(OUTPUT_DIR / "tokenizer"),
        }
        with open(output_path.with_suffix(".json"), "w") as f:
            json.dump(manifest, f, indent=2)


def main():
    OUTPUT_DIR.mkdir(exist_ok=True)

    print("=" * 60)
    print("Gemma-3 TDA QLoRA -> LiteRT-LM Export Pipeline")
    print("=" * 60)

    # Step 1: Load and merge
    model = load_and_merge()

    # Load tokenizer from adapter directory
    tokenizer = AutoTokenizer.from_pretrained(ADAPTER_PATH)

    # Step 2: ONNX
    onnx_path = OUTPUT_DIR / "gemma3_tda.onnx"
    export_to_onnx(model, tokenizer, onnx_path)

    # Step 3: TFLite
    tflite_path = OUTPUT_DIR / "model.tflite"
    convert_onnx_to_tflite(onnx_path, tflite_path)

    # Step 4: .litertlm
    litertlm_path = OUTPUT_DIR / "gemma3_tda_agent.litertlm"
    package_litertlm(tflite_path, tokenizer, litertlm_path)

    print("\n" + "=" * 60)
    print("Export complete!")
    print(f"Output: {OUTPUT_DIR}")
    print("=" * 60)


if __name__ == "__main__":
    main()
