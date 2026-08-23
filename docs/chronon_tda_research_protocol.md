# TDA-Chronon Research Protocol

**Project:** 2D_flat_DeCo — KEM/TDA Materials Lab
**Module:** `experiments/chronon_tda/`
**Version:** 1.0
**Date:** 2026-08-23

---

## 1. Scope & Disclaimer

> **⚠️ SCIENTIFIC DISCLAIMER**
> This module investigates *topological signatures of synthetic time series* using existing TDA pipeline. It does **NOT** claim to detect, prove, or validate "chronons," "chronon particles," "temporal quanta," or any physical theory of time quantization. All results are engineering benchmarks of TDA sensitivity to known temporal structures. Terminology "chronon" appears only as a historical reference to the theoretical concept (see references); experiments use neutral terms: "topological features of synthetic time series."

---

## 2. Research Objective

**Primary Goal:** Validate that the existing TDA pipeline (ripser_cpu + persistence homology H0/H1/H2) is sensitive to known temporal structures in synthetic time series.

**Secondary Goals:**
- Establish null models and statistical baselines
- Quantify false positive rates under noise
- Document reproducible methodology for future extensions
- Separate material science pipeline from time-series research

---

## 3. Data Contract

### Input Specification

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `time_series` | `list[float]` | ✅ | 1D signal, length N |
| `sampling_rate` | `float` | ✅ | Hz (for physical interpretation) |
| `seed` | `int` | ✅ | RNG seed for reproducibility |
| `embedding_config` | `dict` | ✅ | Delay embedding parameters |

### Embedding Config Schema

```json
{
  "method": "delay_embedding",
  "delay": 10,
  "dimension": 3,
  "stride": 1
}
```

### Output Specification

| Field | Type | Description |
|-------|------|-------------|
| `persistence_H0` | `list[tuple[float,float]]` | Birth/death pairs |
| `persistence_H1` | `list[tuple[float,float]]` | Birth/death pairs (loops) |
| `persistence_H2` | `list[tuple[float,float]]` | Birth/death pairs (voids) |
| `betti_summary` | `dict` | H0/H1/H2 counts, max/mean persistence |
| `wasserstein_distance` | `float` | Distance to reference (if applicable) |
| `null_model_p_value` | `float` | Permutation test p-value |
| `metadata` | `dict` | seed, config, versions |

---

## 4. Experiments (Minimum 3)

### Experiment 1: Synthetic Periodic vs Noise Control

| Aspect | Specification |
|--------|---------------|
| **H₀** | Periodic signal + noise has same H1 persistence distribution as pure noise |
| **H₁** | Periodic signal produces statistically distinct H1 features (longer persistence) |
| **Signal** | `sin(2πft) + σ·N(0,1)` vs `σ·N(0,1)` |
| **Parameters** | f ∈ {0.05, 0.1, 0.2} Hz, σ ∈ {0.1, 0.5, 1.0}, N=500 |
| **Metric** | H1 max persistence, H1 sum persistence, persistence entropy |
| **Surrogates** | 1000 phase-randomized surrogates per condition |
| **Effect Criterion** | p < 0.01 (Bonferroni-corrected for 9 conditions) |
| **Negative Control** | Noise vs noise (should yield p ≈ 0.5) |
| **Limitation** | Does not prove "chronons"; only shows TDA detects periodicity |

### Experiment 2: Phase-Shift / Change-Point Detection

| Aspect | Specification |
|--------|---------------|
| **H₀** | Abrupt phase shift produces same persistence as continuous signal |
| **H₁** | Change-point creates topological signature (birth/death cluster at transition) |
| **Signal** | `sin(2πf₁t) for t<T/2` + `sin(2πf₂t + φ) for t≥T/2` |
| **Parameters** | f₁=0.1, f₂∈{0.1,0.15,0.2}, φ∈{0,π/2,π}, T=500 |
| **Metric** | Persistence diagram distance (Wasserstein) pre/post change-point |
| **Surrogates** | 500 time-shifted surrogates |
| **Effect Criterion** | p < 0.05 |
| **Negative Control** | No change-point (f₁=f₂, φ=0) |
| **Limitation** | Sensitivity depends on embedding window; not a general change-point detector |

### Experiment 3: External Real Dataset (Conditional)

| Aspect | Specification |
|--------|---------------|
| **Condition** | Only after **separate approval** with documented provenance |
| **Candidate** | Public EEG/ECG dataset (e.g., PhysioNet) with known states |
| **Preprocessing** | Bandpass, downsample, normalize, artifact removal |
| **Protocol** | Same as Exp 1/2 with domain-appropriate embedding |
| **Documentation** | Full provenance, license, ethical approval if needed |
| **Limitation** | Results specific to dataset; no generalization claim |

---

## 5. Statistical Rigor

| Requirement | Specification |
|-------------|---------------|
| **Random Seed** | Fixed per experiment (e.g., 42, 123, 456) |
| **Surrogates** | ≥ 500 (Exp 1: 1000, Exp 2: 500) |
| **Multiple Comparisons** | Bonferroni or Benjamini-Hochberg FDR |
| **Effect Size** | Report Cohen's d or Cliff's delta alongside p-value |
| **Confidence Intervals** | 95% bootstrap CI for key metrics |
| **Reproducibility** | All configs, seeds, versions logged in output JSON |

---

## 6. Null Models

| Null Model | Construction | Purpose |
|------------|--------------|---------|
| **Phase-randomized** | FFT → randomize phases → iFFT | Preserves power spectrum, destroys temporal structure |
| **Time-shifted** | Circular shift by random offset | Preserves distribution, destroys temporal order |
| **Amplitude-shuffled** | Shuffle amplitudes | Preserves marginal distribution, destroys temporal correlation |
| **AR(1) surrogate** | Fit AR(1), simulate | Preserves autocorrelation structure |

---

## 7. What Results CANNOT Prove

| Claim | Why Not Supported |
|-------|-------------------|
| "Chronons exist" | Topological features ≠ physical particles |
| "Time is quantized" | Persistence ≠ temporal discreteness |
| "Consciousness detected" | No consciousness measure in pipeline |
| "General change-point detector" | Only validated on synthetic signals |
| "Medical diagnosis" | No clinical validation |

---

## 8. Directory Structure

```
experiments/chronon_tda/
├── README.md                    # This protocol summary + run commands
├── config/
│   ├── exp1_periodic.yaml       # Experiment 1 config
│   ├── exp2_changepoint.yaml    # Experiment 2 config
│   └── embedding.yaml           # Shared embedding configs
├── src/
│   ├── __init__.py
│   ├── generate_signals.py      # Synthetic signal generators
│   ├── embed.py                 # Delay embedding
│   ├── compute_persistence.py   # TDA pipeline wrapper
│   ├── null_models.py           # Surrogate generators
│   ├── statistics.py            # Permutation tests, effect sizes
│   └── run_experiment.py        # Main entry point
├── tests/
│   ├── test_generate_signals.py
│   ├── test_embedding.py
│   ├── test_persistence.py
│   └── test_statistics.py
├── output/                      # Git-ignored, for result artifacts
│   ├── exp1_results.json
│   ├── exp2_results.json
│   └── figures/
└── requirements.txt             # Minimal deps (numpy, scipy, ripser, etc.)
```

---

## 9. Roadmap

| Phase | Milestone | Target |
|-------|-----------|--------|
| 1 | Scaffold + synthetic generators + unit tests | Week 1 |
| 2 | Experiment 1 (periodic vs noise) + null models | Week 2 |
| 3 | Experiment 2 (change-point) + stats | Week 3 |
| 4 | Results packaging + figures + report | Week 4 |
| 5 | Preprint-quality analysis (if warranted) | Future |

---

## 10. References

1. **P. Topology** — "Persistent homology for time series" (generic reference)
2. **R. Ghrist** — "Barcodes: The persistent topology of data"
3. **Chronon hypothesis** — Theoretical physics concept (not validated here): https://en.wikipedia.org/wiki/Chronon
4. **PhysioNet** — https://physionet.org/ (for conditional Exp 3)

---

*Generated by Kilo — 2D_flat_DeCo research protocol*
