"""Tests for statistical utilities."""

from __future__ import annotations

import numpy as np
from experiments.chronon_tda.src.statistics import (
    permutation_p_value, cohens_d, cliffs_delta,
    bootstrap_ci, benjamini_hochberg, bonferroni
)


def test_permutation_p_value_greater():
    """One-sided greater p-value."""
    observed = 3.5  # Between 3 and 4
    null = np.array([1.0, 2.0, 3.0, 4.0, 5.0])  # 2/5 >= 3.5
    p = permutation_p_value(observed, null, "greater")
    # p = 2/5 = 0.4, corrected = (0.4*5 + 1)/(5+1) = 3/6 = 0.5
    assert abs(p - 0.5) < 0.01


def test_permutation_p_value_less():
    """One-sided less p-value."""
    observed = 1.0
    null = np.array([1.0, 2.0, 3.0, 4.0, 5.0])  # 1/5 <= 1.0
    p = permutation_p_value(observed, null, "less")
    # (1+1)/(5+1) = 0.333...
    assert abs(p - 1/3) < 0.01


def test_permutation_p_value_two_sided():
    """Two-sided p-value."""
    observed = 5.0
    null = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0])  # 1/7 >= 5, 1/7 <= 5
    p = permutation_p_value(observed, null, "two-sided")
    assert p > 0


def test_cohens_d():
    """Cohen's d for known difference."""
    g1 = np.array([10.0, 10.0, 10.0])
    g2 = np.array([0.0, 0.0, 0.0])
    d = cohens_d(g1, g2)
    g1 = np.array([10.0, 11.0, 9.0])
    g2 = np.array([0.0, 1.0, -1.0])
    d = cohens_d(g1, g2)
    assert d > 0


def test_cliffs_delta():
    """Cliff's delta for clear separation."""
    g1 = np.array([10.0, 11.0, 12.0])
    g2 = np.array([0.0, 1.0, 2.0])
    delta = cliffs_delta(g1, g2)
    assert abs(delta - 1.0) < 0.01


def test_cliffs_delta_no_separation():
    """Cliff's delta for identical distributions."""
    g1 = np.array([1.0, 2.0, 3.0])
    g2 = np.array([1.0, 2.0, 3.0])
    delta = cliffs_delta(g1, g2)
    assert abs(delta) < 0.01


def test_bootstrap_ci():
    """Bootstrap CI contains true mean."""
    np.random.seed(42)
    data = np.random.normal(5.0, 2.0, 100)
    ci = bootstrap_ci(data, np.mean, n_bootstrap=1000, seed=42)
    assert ci[0] < 5.0 < ci[1]


def test_benjamini_hochberg():
    """BH correction rejects correct hypotheses."""
    pvals = np.array([0.001, 0.01, 0.04, 0.2, 0.5])
    rejected = benjamini_hochberg(pvals, alpha=0.05)
    assert rejected[0] and rejected[1]
    assert not rejected[2] and not rejected[3] and not rejected[4]


def test_bonferroni():
    """Bonferroni is more conservative."""
    pvals = np.array([0.001, 0.01, 0.04])
    rejected_bh = benjamini_hochberg(pvals, alpha=0.05)
    rejected_bon = bonferroni(pvals, alpha=0.05)
    assert np.sum(rejected_bon) <= np.sum(rejected_bh)
