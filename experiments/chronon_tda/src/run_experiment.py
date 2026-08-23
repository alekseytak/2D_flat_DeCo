"""Main experiment runner for chronon_tda benchmarks."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

import numpy as np

# Add project root
PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT))

from experiments.chronon_tda.src.generate_signals import (  # noqa: E402
    SignalConfig, generate_all_conditions, generate_changepoint_conditions
)  # noqa: E402
from experiments.chronon_tda.src.embed import EmbeddingConfig, delay_embedding  # noqa: E402
from experiments.chronon_tda.src.compute_persistence import (  # noqa: E402
    compute_persistence, TDAConfig, summarize_persistence
)  # noqa: E402
from experiments.chronon_tda.src.null_models import generate_surrogates  # noqa: E402
from experiments.chronon_tda.src.statistics import (  # noqa: E402
    permutation_p_value, cohens_d, cliffs_delta
)  # noqa: E402


@dataclass(frozen=True)
class ExperimentConfig:
    """Experiment-level configuration."""
    experiment_id: str
    signal_length: int = 500
    sampling_rate: float = 100.0
    seed: int = 42
    embedding: EmbeddingConfig = EmbeddingConfig()
    tda: TDAConfig = TDAConfig()
    n_surrogates: int = 500
    surrogate_method: str = "phase_randomized"
    alpha: float = 0.05
    output_dir: str = "output"


def run_experiment_1_periodic_vs_noise(config: ExperimentConfig) -> dict:
    """Experiment 1: Periodic signal vs noise control."""
    print("=== Experiment 1: Periodic vs Noise ===")

    # Generate conditions
    sig_config = SignalConfig(
        length=config.signal_length,
        sampling_rate=config.sampling_rate,
        seed=config.seed
    )
    conditions = generate_all_conditions(sig_config)

    results = {
        "experiment_id": config.experiment_id,
        "description": "Periodic signal + noise vs pure noise (H1 persistence)",
        "conditions": {},
        "comparisons": [],
    }

    # Compute persistence for each condition
    for name, signal in conditions.items():
        print(f"  Computing: {name}")
        embedded = delay_embedding(signal, config.embedding)
        persistence = compute_persistence(embedded, config.tda)
        summary = summarize_persistence(persistence["persistence_pairs"])

        # Generate surrogates for null distribution
        surrogates = generate_surrogates(
            signal,
            n_surrogates=config.n_surrogates,
            method=config.surrogate_method,
            base_seed=config.seed
        )
        surrogate_stats = []
        for s in surrogates:
            emb = delay_embedding(s, config.embedding)
            pers = compute_persistence(emb, config.tda)
            surrogate_stats.append(summarize_persistence(pers["persistence_pairs"]).get("H1_sum_pers", 0.0))

        obs_h1_sum = summary.get("H1_sum_pers", 0.0)
        p_val = permutation_p_value(obs_h1_sum, np.array(surrogate_stats), "greater")

        results["conditions"][name] = {
            "signal_stats": {"mean": float(np.mean(signal)), "std": float(np.std(signal))},
            "embedding": config.embedding.to_dict(),
            "persistence_summary": summary,
            "observed_H1_sum_pers": obs_h1_sum,
            "null_H1_sum_pers": {
                "mean": float(np.mean(surrogate_stats)),
                "std": float(np.std(surrogate_stats)),
            },
            "p_value": p_val,
            "significant": p_val < config.alpha,
        }

    # Comparisons: periodic vs noise
    noise_conditions = ["white_noise", "colored_noise_beta1"]
    periodic_conditions = [k for k in conditions.keys() if "sinusoid" in k]

    for per in periodic_conditions:
        for noi in noise_conditions:
            d = cohens_d(
                np.array([results["conditions"][per]["observed_H1_sum_pers"]]),
                np.array([results["conditions"][noi]["observed_H1_sum_pers"]])
            )
            delta = cliffs_delta(
                np.array([results["conditions"][per]["observed_H1_sum_pers"]]),
                np.array([results["conditions"][noi]["observed_H1_sum_pers"]])
            )
            results["comparisons"].append({
                "periodic": per,
                "noise": noi,
                "cohens_d": d,
                "cliffs_delta": delta,
            })

    return results


def run_experiment_2_changepoint(config: ExperimentConfig) -> dict:
    """Experiment 2: Change-point detection."""
    print("=== Experiment 2: Change-Point ===")

    sig_config = SignalConfig(
        length=config.signal_length,
        sampling_rate=config.sampling_rate,
        seed=config.seed
    )
    conditions = generate_changepoint_conditions(sig_config)

    results = {
        "experiment_id": config.experiment_id,
        "description": "Abrupt frequency/phase change-point detection via persistence shift",
        "conditions": {},
    }

    for name, signal in conditions.items():
        print(f"  Computing: {name}")
        embedded = delay_embedding(signal, config.embedding)
        persistence = compute_persistence(embedded, config.tda)
        summary = summarize_persistence(persistence["persistence_pairs"])

        # For change-point, compare first vs second half
        mid = len(signal) // 2
        first_half = signal[:mid]
        second_half = signal[mid:]

        # Embed each half
        emb1 = delay_embedding(first_half, config.embedding)
        emb2 = delay_embedding(second_half, config.embedding)

        pers1 = compute_persistence(emb1, config.tda)
        pers2 = compute_persistence(emb2, config.tda)

        sum1 = summarize_persistence(pers1["persistence_pairs"])
        sum2 = summarize_persistence(pers2["persistence_pairs"])

        # Wasserstein-like distance (simplified: L1 on summary stats)
        keys = set(sum1.keys()) | set(sum2.keys())
        dist = sum(abs(sum1.get(k, 0) - sum2.get(k, 0)) for k in keys)

        results["conditions"][name] = {
            "persistence_summary": summary,
            "first_half_summary": sum1,
            "second_half_summary": sum2,
            "half_distance": float(dist),
        }

    return results


def main():
    # Default config
    config = ExperimentConfig(
        experiment_id="chronon_tda_benchmark_v1",
        signal_length=500,
        sampling_rate=100.0,
        seed=42,
        embedding=EmbeddingConfig(delay=10, dimension=3, stride=1),
        tda=TDAConfig(backend="ripser_cpu", geometry_mode="simple", max_radius=2.0, max_dimension=2),
        n_surrogates=500,
        surrogate_method="phase_randomized",
        alpha=0.05,
        output_dir="output"
    )

    output_dir = Path(config.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Run experiments
    all_results = {
        "metadata": {
            "project": "2D_flat_DeCo",
            "module": "chronon_tda",
            "version": "1.0",
            "disclaimer": "Measures topological features of synthetic time series. Does not prove chronons.",
            "config": asdict(config),
        },
        "experiment_1": run_experiment_1_periodic_vs_noise(config),
        "experiment_2": run_experiment_2_changepoint(config),
    }

    # Save results
    output_file = output_dir / f"{config.experiment_id}_results.json"
    with open(output_file, "w") as f:
        json.dump(all_results, f, indent=2, default=str)

    print(f"\n✅ Results saved to: {output_file}")
    print(f"   Experiment 1 conditions: {len(all_results['experiment_1']['conditions'])}")
    print(f"   Experiment 2 conditions: {len(all_results['experiment_2']['conditions'])}")

    return all_results


if __name__ == "__main__":
    main()
