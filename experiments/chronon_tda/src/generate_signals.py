"""Synthetic signal generators for TDA-Chronon benchmarks.

All generators are deterministic given a seed.
"""

from __future__ import annotations

import numpy as np
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class SignalConfig:
    """Configuration for synthetic signal generation."""
    length: int = 500
    sampling_rate: float = 100.0  # Hz
    seed: int = 42


def _rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


def white_noise(config: SignalConfig) -> np.ndarray:
    """Gaussian white noise."""
    rng = _rng(config.seed)
    return rng.normal(0.0, 1.0, size=config.length)


def colored_noise(config: SignalConfig, beta: float = 1.0) -> np.ndarray:
    """1/f^beta colored noise via FFT filtering."""
    rng = _rng(config.seed)
    n = config.length
    white = rng.normal(0.0, 1.0, size=n)
    freqs = np.fft.rfftfreq(n)
    # Avoid division by zero at DC
    with np.errstate(divide='ignore', invalid='ignore'):
        filter_ = np.where(freqs > 0, freqs ** (-beta / 2.0), 0.0)
    colored = np.fft.irfft(np.fft.rfft(white) * filter_, n=n)
    # Normalize to unit variance
    return colored / (np.std(colored) + 1e-12)


def sinusoidal(config: SignalConfig, frequency: float = 0.1, amplitude: float = 1.0, phase: float = 0.0) -> np.ndarray:
    """Pure sinusoidal signal."""
    t = np.arange(config.length) / config.sampling_rate
    return amplitude * np.sin(2.0 * np.pi * frequency * t + phase)


def sinusoidal_plus_noise(config: SignalConfig, frequency: float = 0.1, amplitude: float = 1.0,
                           noise_std: float = 0.5, phase: float = 0.0) -> np.ndarray:
    """Sinusoid + Gaussian noise."""
    rng = _rng(config.seed)
    signal = sinusoidal(config, frequency, amplitude, phase)
    noise = rng.normal(0.0, noise_std, size=config.length)
    return signal + noise


def change_point_signal(config: SignalConfig,
                         freq1: float = 0.1, freq2: float = 0.15,
                         phase_shift: float = 0.0,
                         change_point: int | None = None,
                         amplitude: float = 1.0) -> np.ndarray:
    """Signal with abrupt frequency/phase change at change_point."""
    if change_point is None:
        change_point = config.length // 2
    t = np.arange(config.length) / config.sampling_rate
    signal = np.zeros(config.length)
    # First segment
    mask1 = t < (change_point / config.sampling_rate)
    signal[mask1] = amplitude * np.sin(2.0 * np.pi * freq1 * t[mask1])
    # Second segment
    mask2 = ~mask1
    signal[mask2] = amplitude * np.sin(2.0 * np.pi * freq2 * t[mask2] + phase_shift)
    return signal


def generate_all_conditions(config: SignalConfig) -> dict[str, np.ndarray]:
    """Generate all synthetic conditions for Experiment 1."""
    return {
        "white_noise": white_noise(config),
        "colored_noise_beta1": colored_noise(config, beta=1.0),
        "sinusoidal_f01": sinusoidal(config, frequency=0.05),
        "sinusoidal_f02": sinusoidal(config, frequency=0.1),
        "sinusoidal_f03": sinusoidal(config, frequency=0.2),
        "sinusoid_f01_noise01": sinusoidal_plus_noise(config, frequency=0.05, noise_std=0.1),
        "sinusoid_f01_noise05": sinusoidal_plus_noise(config, frequency=0.05, noise_std=0.5),
        "sinusoid_f01_noise10": sinusoidal_plus_noise(config, frequency=0.05, noise_std=1.0),
        "sinusoid_f02_noise05": sinusoidal_plus_noise(config, frequency=0.1, noise_std=0.5),
        "sinusoid_f03_noise05": sinusoidal_plus_noise(config, frequency=0.2, noise_std=0.5),
    }


def generate_changepoint_conditions(config: SignalConfig) -> dict[str, np.ndarray]:
    """Generate all conditions for Experiment 2 (change-point)."""
    conditions = {}
    for freq2 in [0.1, 0.15, 0.2]:
        for phase in [0.0, np.pi/2, np.pi]:
            key = f"cp_f2_{freq2:.2f}_phi_{phase:.2f}"
            conditions[key] = change_point_signal(
                config, freq1=0.1, freq2=freq2, phase_shift=phase
            )
    # Control: no change
    conditions["control_no_change"] = change_point_signal(
        config, freq1=0.1, freq2=0.1, phase_shift=0.0
    )
    return conditions


SignalType = Literal["white_noise", "colored_noise", "sinusoidal",
                     "sinusoidal_plus_noise", "change_point"]


def generate(signal_type: SignalType, config: SignalConfig, **kwargs) -> np.ndarray:
    """Unified generator dispatch."""
    dispatch = {
        "white_noise": white_noise,
        "colored_noise": colored_noise,
        "sinusoidal": sinusoidal,
        "sinusoidal_plus_noise": sinusoidal_plus_noise,
        "change_point": change_point_signal,
    }
    if signal_type not in dispatch:
        raise ValueError(f"Unknown signal_type: {signal_type}")
    return dispatch[signal_type](config, **kwargs)
