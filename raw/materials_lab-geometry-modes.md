# materials-lab TDA Geometry Modes (Phase D)

## Overview
Phase D introduces three geometry modes for generating point clouds from material embeddings (`z_m`) before running TDA with the `ripser` backend.

## Geometry Modes

| Mode | Description | Deterministic | Use Case |
|------|-------------|---------------|----------|
| `simple` | Parametric curve (circle/helix) anchored by embedding components | Yes | Fast baseline, reproducible |
| `montecarlo` | Base curve + seeded Gaussian noise | Yes (with `--tda-random-seed`) | Stochastic robustness testing |
| `ulam` | Ulam spiral grid with embedding-driven drift and lift | Yes (with `--tda-random-seed`) | Structured filament-like clouds |

## CLI Usage
```bash
python materials_lab_cli.py lab run-tda \
  --input data/smoke/one_ok.csv \
  --output /tmp/tda_out.json \
  --tda-backend ripser \
  --tda-geometry simple|montecarlo|ulam \
  --tda-num-points 64 \
  --tda-random-seed 123 \
  --max-radius 1.0 \
  --max-dimension 2
```

## Test Coverage
Все три режима (simple, montecarlo, ulam) покрыты Phase D smoke tests с backend ripser.