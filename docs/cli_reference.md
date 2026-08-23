# CLI Reference

The `materials_lab_cli.py` CLI provides commands for TDA analysis and chat inference.

## Usage

```bash
python materials_lab_cli.py lab <command> [options]
```

## Commands

### `lab run-tda`

Run the full TDA pipeline for a material.

```bash
python materials_lab_cli.py lab run-tda \
  --material-id 2dm-1 \
  --output data/tda/tda_out.json \
  --max-radius 1.0 \
  --max-dimension 2
```

**Flags:**

| Flag | Default | Description |
|------|---------|-------------|
| `--material-id` | — | Material identifier (e.g. `2dm-1`). |
| `--input` | — | **Deprecated alias for `--material-id`.** Still accepted for backward compatibility. |
| `--output` | `data/tda/tda_out.json` | Path to write the TDA JSON result. |
| `--tda-backend` | `ripser_cpu` | TDA backend: `ripser_cpu`, `ripser_gpu`, or `placeholder`. |
| `--tda-geometry` | `montecarlo` | Point-cloud geometry mode: `simple`, `montecarlo`, or `ulam`. |
| `--tda-num-points` | `256` | Number of points in the generated point cloud. |
| `--max-radius` | `1.0` | Maximum persistence radius. |
| `--max-dimension` | `2` | Maximum homology dimension. |

### `lab compute-embeddings`

Compute or load embeddings (Phase A stub).

```bash
python materials_lab_cli.py lab compute-embeddings \
  --input data/raw/embeddings.csv \
  --output data/embeddings/embeddings_out.csv
```

### `lab compute-nems`

Compute NEMS scores from TDA output.

```bash
python materials_lab_cli.py lab compute-nems \
  --input-tda data/tda/tda_out.json \
  --output data/nems/nems_scores.json
```

### `lab compute-flatness-kpi`

Compute flatness KPI from normalized structures.

> **Note:** This command uses a stub/hash-based flatness KPI for Phase C.
> The values are deterministic approximations for demonstration and testing
> only — they are NOT physically exact Stotal computations and should NOT
> be used for scientific conclusions or production evaluation.

```bash
python materials_lab_cli.py lab compute-flatness-kpi \
  --input data/structures/normalized.json \
  --output data/kpi/flatness_kpi.json
```

### `lab export-quantum-bundle`

Export quantum bundle from TDA + NEMS + KPI data.

```bash
python materials_lab_cli.py lab export-quantum-bundle \
  --input-tda data/tda/tda_out.json \
  --input-nems data/nems/nems_scores.json \
  --input-kpi data/kpi/flatness_kpi.json \
  --output data/exports/quantum-bundle.v0.json
```

### `lab export-json`

Export material scores as JSON (Phase A).

```bash
python materials_lab_cli.py lab export-json \
  --input-scores data/scores.json \
  --output data/exports/material-score.v0.json
```

### `lab load-2d-structures`

Normalize 2D structure records (Phase C stub).

```bash
python materials_lab_cli.py lab load-2d-structures \
  --input data/raw/structures.json \
  --output data/kpi/structures_normalized.json
```

### `lab chat`

Chat with a local model. Supports two backends:

| Backend | Description |
|---------|-------------|
| `gguf` (default) | Uses `llama-cpp-python` with a GGUF model (Gemma-3-270M Q4_K_M) |
| `litertlm` | Uses LiteRT-LM via the FastAPI backend (`generate_reply`) |

**GGUF mode** (default):

```bash
# Single-turn inference
python materials_lab_cli.py lab chat \
  --model gemma3_tda_model_q4_k_m.gguf \
  --prompt "Explain TDA in one sentence." \
  --n-tokens 256

# HTTP server with chat UI
python materials_lab_cli.py lab chat \
  --model gemma3_tda_model_q4_k_m.gguf \
  --server --port 8080
```

**LiteRT-LM mode**:

```bash
# Single-turn inference using LiteRT-LM backend
python materials_lab_cli.py lab chat \
  --backend litertlm \
  --prompt "What is topological data analysis?" \
  --n-tokens 256
```

> **Note:** LiteRT-LM mode requires `litert-lm-api` installed and a valid `.litertlm` model file. On macOS, `litert-lm-api` is not available on PyPI, so this mode falls back to the FastAPI server (`lab serve`).

### `lab serve`

Start the KEM/TDA Chat API server (FastAPI + uvicorn).

```bash
python materials_lab_cli.py lab serve \
  --host 0.0.0.0 \
  --port 8000
```

Or set the model path via environment variable:

```bash
export KEM_LITERTLM_PATH=/path/to/qwen3-0.6b-kem-tda.litertlm
python materials_lab_cli.py lab serve
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `KEM_LITERTLM_PATH` | `qwen3-0.6b-kem-tda.litertlm` | Path to the `.litertlm` model file for LiteRT-LM inference |
| `KEM_PROFILE` | `tda` | KEM profile: `tda`, `chrono`, or `ethics` |
| `KEM_LITERTLM_ENABLED` | `true` | Enable LiteRT-LM before local/API fallbacks |
| `KEM_LITERTLM_BASE` | empty | Base directory for profile-specific `.litertlm` files |
| `KEM_GGUF_PATH` | `gemma3_tda_model_q4_k_m.gguf` | Relative or absolute path to the GGUF fallback model |
| `GGUF_ENABLED` | `true` | Enable the local GGUF fallback |
