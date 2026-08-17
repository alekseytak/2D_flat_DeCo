# LiteRT-LM on-device stack — parallel execution plan

## Goal
On-device KEM/TDA agent: Qwen3-0.6B → `.litertlm` → local inference + TTS voice, packaged as desktop/mobile/web app.

## Parallel tracks

### Track A: Colab heavy lifting (GPU required)
- **A1**: Qwen3-0.6B fine-tuning on `kem_tda_instructions_all.jsonl`
- **A2**: Merge LoRA → base model
- **A3**: Convert fine-tuned model → `.litertlm` via `litert-torch`
- **A4**: Validate `.litertlm` with `litert-lm` CLI
- **A5**: Optional: Qwen3-TTS fine-tuning + `.tflite` export

### Track B: Local packaging (no GPU needed)
- **B1**: LiteRT-LM runtime integration for our `.litertlm`
- **B2**: Chat UI server around LiteRT-LM Engine
- **B3**: Pake wrapper for desktop app packaging
- **B4**: TTS pipeline integration (Qwen3-TTS or Kokoro-82M)

### Track C: Project hygiene (already started)
- **C1**: Remove junk files ✅ done
- **C2**: `.gitignore` cleanup
- **C3**: Documentation updates

## Execution order

```
Week 1:
  A1 → A2 → A3 → A4  (Colab)
  B1 → B2             (local, parallel to A)
  C2 → C3             (local)

Week 2:
  B3 → B4             (local)
  A5                   (Colab, optional)
  Integration test
```

## Key decisions
- **LLM**: `Qwen/Qwen3-0.6B` (Apache-2.0, GPU Android, 475-586 MB)
- **TTS**: `litert-community/Qwen3-TTS-12Hz-0.6B-Base` (Apache-2.0, 10 languages, voice cloning)
- **Packaging**: Pake for desktop, LiteRT-LM for mobile/web
- **Fine-tuning**: QLoRA in Colab T4, then merge and convert
