"""Statistical utilities for chronon_tda experiments."""

from __future__ import annotations

import numpy as np
from typing import Callable, Literal


def permutation_p_value(observed: float,
                        null_distribution: np.ndarray,
                        alternative: Literal["greater", "less", "two-sided"] = "greater") -> float:
    """
    Compute p-value from permutation null distribution.

    Args:
        observed: Observed test statistic
        null_distribution: Array of null statistics (surrogate results)
        alternative: "greater" (observed > null), "less", or "two-sided"

    Returns:
        p-value
    """
    null = np.asarray(null_distribution)
    if alternative == "greater":
        p = np.mean(null >= observed)
    elif alternative == "less":
        p = np.mean(null <= observed)
    else:  # two-sided
        p = 2 * min(np.mean(null >= observed), np.mean(null <= observed))

    # Add 1/(n+1) correction for discrete permutation
    return float((p * len(null) + 1) / (len(null) + 1))


def cohens_d(group1: np.ndarray, group2: np.ndarray) -> float:
    """Cohen's d effect size for two independent groups."""
    n1, n2 = len(group1), len(group2)
    var1, var2 = np.var(group1, ddof=1), np.var(group2, ddof=1)
    pooled_std = np.sqrt(((n1 - 1) * var1 + (n2 - 1) * var2) / (n1 + n2 - 2))
    if pooled_std == 0:
        return 0.0
    return float((np.mean(group1) - np.mean(group2)) / pooled_std)


def cliffs_delta(group1: np.ndarray, group2: np.ndarray) -> float:
    """Cliff's delta (non-parametric effect size)."""
    n1, n2 = len(group1), len(group2)
    if n1 == 0 or n2 == 0:
        return 0.0
    # Vectorized comparison
    diff = group1[:, None] - group2[None, :]
    greater = np.sum(diff > 0)
    less = np.sum(diff < 0)
    return float((greater - less) / (n1 * n2))


def bootstrap_ci(data: np.ndarray,
                 statistic: Callable[[np.ndarray], float] = np.mean,
                 n_bootstrap: int = 10000,
                 confidence: float = 0.95,
                 seed: int = 42) -> tuple[float, float]:
    """Bootstrap confidence interval for a statistic."""
    rng = np.random.default_rng(seed)
    data = np.asarray(data)
    n = len(data)
    if n == 0:
        return (np.nan, np.nan)

    boot_stats = []
    for _ in range(n_bootstrap):
        sample = rng.choice(data, size=n, replace=True)
        boot_stats.append(statistic(sample))

    alpha = (1 - confidence) / 2
    lower = np.percentile(boot_stats, 100 * alpha)
    upper = np.percentile(boot_stats, 100 * (1 - alpha))
    return float(lower), float(upper)


def benjamini_hochberg(p_values: np.ndarray, alpha: float = 0.05) -> np.ndarray:
    """Benjamini-Hochberg FDR correction. Returns boolean array of rejected hypotheses."""
    p = np.asarray(p_values)
    n = len(p)
    if n == 0:
        return np.array([], dtype=bool)

    order = np.argsort(p)
    ranked = p[order]
    thresholds = alpha * np.arange(1, n + 1) / n
    rejected = ranked <= thresholds

    # Find largest k where p[k] <= threshold
    if np.any(rejected):
        k = np.max(np.where(rejected)[0])
        rejected[:k+1] = True
        rejected[k+1:] = False

    # Map back to original order
    result = np.zeros(n, dtype=bool)
    result[order] = rejected
    return result


def bonferroni(p_values: np.ndarray, alpha: float = 0.05) -> np.ndarray:
    """Bonferroni correction."""
    return np.asarray(p_values) <= (alpha / len(p_values)) if len(p_values) > 0 else np.array([], dtype=bool)
