"""Null model generators for permutation/surrogate testing."""

from __future__ import annotations

import numpy as np
from typing import Literal


def phase_randomized(signal: np.ndarray, seed: int = 42) -> np.ndarray:
    """
    Phase-randomized surrogate (Fourier transform phase shuffling).
    Preserves power spectrum, destroys temporal structure.
    """
    rng = np.random.default_rng(seed)
    signal = np.asarray(signal, dtype=float).ravel()
    n = len(signal)

    # FFT
    fft = np.fft.rfft(signal)
    amplitudes = np.abs(fft)
    phases = np.angle(fft)

    # Randomize phases (keep DC and Nyquist real)
    new_phases = phases.copy()
    # Only randomize non-DC, non-Nyquist
    n_phases = len(phases)
    if n_phases > 2:
        new_phases[1:-1] = rng.uniform(-np.pi, np.pi, size=n_phases - 2)

    # Reconstruct
    new_fft = amplitudes * np.exp(1j * new_phases)
    surrogate = np.fft.irfft(new_fft, n=n)

    # Normalize to match original variance
    surrogate = surrogate / (np.std(surrogate) + 1e-12) * np.std(signal)
    return surrogate


def time_shifted(signal: np.ndarray, seed: int = 42) -> np.ndarray:
    """
    Circular time shift surrogate.
    Preserves distribution and autocorrelation, destroys temporal order.
    """
    rng = np.random.default_rng(seed)
    signal = np.asarray(signal, dtype=float).ravel()
    n = len(signal)
    shift = rng.integers(1, n - 1)  # Non-trivial shift
    return np.roll(signal, shift)


def amplitude_shuffled(signal: np.ndarray, seed: int = 42) -> np.ndarray:
    """
    Amplitude-shuffled surrogate.
    Preserves marginal distribution, destroys temporal correlation.
    """
    rng = np.random.default_rng(seed)
    signal = np.asarray(signal, dtype=float).ravel()
    return rng.permutation(signal)


def ar1_surrogate(signal: np.ndarray, seed: int = 42) -> np.ndarray:
    """
    AR(1) model surrogate.
    Fits AR(1) to signal, simulates new realization.
    Preserves approximate autocorrelation structure.
    """
    rng = np.random.default_rng(seed)
    signal = np.asarray(signal, dtype=float).ravel()
    n = len(signal)

    # Fit AR(1): x_t = phi * x_{t-1} + epsilon
    x_lag = signal[:-1]
    x_curr = signal[1:]
    phi = np.sum(x_curr * x_lag) / (np.sum(x_lag**2) + 1e-12)
    phi = np.clip(phi, -0.99, 0.99)  # Stability

    # Residuals
    residuals = x_curr - phi * x_lag
    sigma = np.std(residuals)

    # Simulate
    surrogate = np.zeros(n)
    surrogate[0] = signal[0]  # Start with same initial
    for i in range(1, n):
        surrogate[i] = phi * surrogate[i-1] + rng.normal(0.0, sigma)

    return surrogate


def generate_surrogates(signal: np.ndarray,
                        n_surrogates: int = 100,
                        method: Literal["phase_randomized", "time_shifted",
                                        "amplitude_shuffled", "ar1"] = "phase_randomized",
                        base_seed: int = 42) -> list[np.ndarray]:
    """Generate multiple surrogates of a signal."""
    dispatch = {
        "phase_randomized": phase_randomized,
        "time_shifted": time_shifted,
        "amplitude_shuffled": amplitude_shuffled,
        "ar1": ar1_surrogate,
    }
    if method not in dispatch:
        raise ValueError(f"Unknown method: {method}")

    func = dispatch[method]
    return [func(signal, seed=base_seed + i) for i in range(n_surrogates)]
