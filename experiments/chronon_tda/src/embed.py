"""Delay embedding for time series → point cloud conversion."""

from __future__ import annotations

import numpy as np
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class EmbeddingConfig:
    """Delay embedding configuration."""
    method: Literal["delay_embedding"] = "delay_embedding"
    delay: int = 10
    dimension: int = 3
    stride: int = 1

    def to_dict(self) -> dict:
        return {
            "method": self.method,
            "delay": self.delay,
            "dimension": self.dimension,
            "stride": self.stride,
        }


def delay_embedding(signal: np.ndarray, config: EmbeddingConfig) -> np.ndarray:
    """
    Convert 1D time series to point cloud via delay embedding.

    Takens' embedding: X[i] = [signal[i], signal[i+delay], ..., signal[i+(dim-1)*delay]]

    Args:
        signal: 1D array of shape (N,)
        config: EmbeddingConfig with delay, dimension, stride

    Returns:
        Point cloud of shape (M, dimension) where M = (N - (dim-1)*delay) // stride
    """
    signal = np.asarray(signal, dtype=float).ravel()
    n = signal.shape[0]
    dim = config.dimension
    delay = config.delay
    stride = config.stride

    if dim < 2:
        raise ValueError("embedding dimension must be >= 2")
    if delay < 1:
        raise ValueError("delay must be >= 1")
    if stride < 1:
        raise ValueError("stride must be >= 1")

    max_idx = n - (dim - 1) * delay
    if max_idx <= 0:
        raise ValueError(f"Signal too short for embedding: need n > {(dim-1)*delay}, got {n}")

    n_points = (max_idx - 1) // stride + 1
    points = np.zeros((n_points, dim), dtype=float)

    for i in range(dim):
        start = i * delay
        end = start + n_points * stride
        points[:, i] = signal[start:end:stride]

    return points


def validate_embedding(signal: np.ndarray, config: EmbeddingConfig) -> dict:
    """Validate embedding parameters and return metadata."""
    signal = np.asarray(signal).ravel()
    n = signal.shape[0]
    dim = config.dimension
    delay = config.delay
    stride = config.stride

    max_idx = n - (dim - 1) * delay
    if max_idx <= 0:
        return {"valid": False, "reason": "signal too short", "n_points": 0}

    n_points = (max_idx - 1) // stride + 1
    return {
        "valid": True,
        "n_points": n_points,
        "dimension": dim,
        "delay": delay,
        "stride": stride,
        "signal_length": n,
        "config": config.to_dict(),
    }
