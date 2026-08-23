"""Tests for delay embedding."""

from __future__ import annotations

import numpy as np
from experiments.chronon_tda.src.embed import EmbeddingConfig, delay_embedding, validate_embedding


def test_delay_embedding_basic():
    """Basic embedding produces correct shape."""
    signal = np.arange(20, dtype=float)
    config = EmbeddingConfig(delay=2, dimension=3, stride=1)
    embedded = delay_embedding(signal, config)

    # N=20, dim=3, delay=2 → max_idx = 20 - 2*2 = 16 → 16 points
    assert embedded.shape == (16, 3)

    # Check first point
    expected_first = np.array([0, 2, 4])
    assert np.allclose(embedded[0], expected_first)


def test_delay_embedding_stride():
    """Stride reduces number of points."""
    signal = np.arange(20, dtype=float)
    config = EmbeddingConfig(delay=1, dimension=2, stride=2)
    embedded = delay_embedding(signal, config)

    # N=20, dim=2, delay=1, stride=2 → max_idx = 19 → (19-1)//2 + 1 = 10 points
    assert embedded.shape == (10, 2)


def test_delay_embedding_too_short():
    """Short signal raises error."""
    signal = np.arange(3, dtype=float)
    config = EmbeddingConfig(delay=2, dimension=3)
    try:
        delay_embedding(signal, config)
        assert False, "Should have raised ValueError"
    except ValueError:
        pass


def test_validate_embedding():
    """Validation returns correct metadata."""
    signal = np.arange(20, dtype=float)
    config = EmbeddingConfig(delay=2, dimension=3, stride=1)
    meta = validate_embedding(signal, config)

    assert meta["valid"] is True
    assert meta["n_points"] == 16
    assert meta["dimension"] == 3
    assert meta["signal_length"] == 20
