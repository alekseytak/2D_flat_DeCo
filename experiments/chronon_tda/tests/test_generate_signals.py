"""Tests for signal generation."""

from __future__ import annotations

import numpy as np
from experiments.chronon_tda.src.generate_signals import (
    SignalConfig, white_noise, sinusoidal,
    change_point_signal, generate_all_conditions
)


def test_white_noise_deterministic():
    """Same seed produces identical output."""
    config = SignalConfig(length=100, seed=42)
    a = white_noise(config)
    b = white_noise(config)
    assert np.allclose(a, b)


def test_white_noise_different_seeds():
    """Different seeds produce different output."""
    config1 = SignalConfig(length=100, seed=42)
    config2 = SignalConfig(length=100, seed=43)
    a = white_noise(config1)
    b = white_noise(config2)
    assert not np.allclose(a, b)


def test_sinusoidal_properties():
    """Sinusoid has correct frequency."""
    config = SignalConfig(length=1000, sampling_rate=100.0, seed=42)
    freq = 0.1  # Hz
    sig = sinusoidal(config, frequency=freq)

    # Check zero crossings ≈ 2*freq*N/sampling_rate
    zero_crossings = np.sum(np.diff(np.sign(sig)) != 0)
    expected = 2 * freq * config.length / config.sampling_rate
    assert abs(zero_crossings - expected) < 5  # Allow some tolerance


def test_change_point_signal():
    """Change point signal has different frequency before/after."""
    config = SignalConfig(length=200, seed=42)
    sig = change_point_signal(config, freq1=0.05, freq2=0.2, change_point=100)

    # First half: lower frequency
    # Second half: higher frequency
    # Just check it runs and produces correct shape
    assert sig.shape == (200,)
    assert not np.allclose(sig[:100], sig[100:])


def test_generate_all_conditions():
    """All conditions generated with correct keys."""
    config = SignalConfig(length=100, seed=42)
    conditions = generate_all_conditions(config)

    expected_keys = {
        "white_noise", "colored_noise_beta1",
        "sinusoidal_f01", "sinusoidal_f02", "sinusoidal_f03",
        "sinusoid_f01_noise01", "sinusoid_f01_noise05", "sinusoid_f01_noise10",
        "sinusoid_f02_noise05", "sinusoid_f03_noise05",
    }
    assert set(conditions.keys()) == expected_keys
    for v in conditions.values():
        assert v.shape == (100,)
