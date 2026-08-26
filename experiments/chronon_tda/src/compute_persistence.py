"""Persistence homology computation wrapper for chronon_tda experiments.

Uses the existing project TDA pipeline (ripser_cpu backend) to avoid
duplicating PH algorithms.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

# Add project root to path for imports
PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT))

from unda_kem_materials_lab.tda.backend import run_tda_backend  # noqa: E402
from unda_kem_materials_lab.tda.betti import compute_betti_profile  # noqa: E402


@dataclass(frozen=True)
class TDAConfig:
    """TDA backend configuration for experiments."""

    backend: str = "ripser_cpu"
    geometry_mode: str = "simple"  # Use simple for point clouds
    max_radius: float = 2.0
    max_dimension: int = 2
    n_points: int = 256  # Not used for pre-computed point clouds


def compute_persistence(
    point_cloud: np.ndarray, config: TDAConfig | None = None
) -> dict[str, Any]:
    """
    Compute persistence diagrams for a point cloud using project TDA backend.

    Args:
        point_cloud: Array of shape (N, D) where D=2 or 3
        config: TDAConfig with backend parameters

    Returns:
        Dict with persistence pairs, betti summary, and metadata
    """
    if config is None:
        config = TDAConfig()

    # Ensure point cloud is 2D or 3D
    pc = np.asarray(point_cloud, dtype=float)
    if pc.ndim != 2:
        raise ValueError(f"point_cloud must be 2D, got shape {pc.shape}")
    if pc.shape[1] not in (2, 3):
        raise ValueError(f"point_cloud must be 2D or 3D, got {pc.shape[1]}D")

    # Run TDA backend
    # For point clouds, we use 'simple' geometry mode which treats input as point cloud
    result = run_tda_backend(
        z_m=pc.flatten(),  # backend expects flat array; will reshape based on geometry_mode
        geometry_mode=config.geometry_mode,
        num_points=config.n_points,
        max_radius=config.max_radius,
        max_dimension=config.max_dimension,
        backend=config.backend,
    )

    # The canonical backend returns TdaBackendResult, while older callers may
    # still provide a mapping. Normalize both forms at this boundary.
    persistence_pairs: dict[int, list[tuple[float, float]]] = {}
    if hasattr(result, "persistencePairs"):
        for pair in result.persistencePairs:
            dim = int(pair["dim"])
            persistence_pairs.setdefault(dim, []).append(
                (float(pair["birth"]), float(pair["death"]))
            )
    else:
        persistence_raw = result.get("persistence_pairs", {})
        for dim_str, pairs in persistence_raw.items():
            dim = int(dim_str)
            persistence_pairs[dim] = [(float(b), float(d)) for b, d in pairs]

    # Compute Betti profile
    betti = compute_betti_profile(persistence_pairs)

    return {
        "persistence_pairs": persistence_pairs,
        "betti_summary": betti,
        "point_cloud_shape": pc.shape,
        "config": {
            "backend": config.backend,
            "geometry_mode": config.geometry_mode,
            "max_radius": config.max_radius,
            "max_dimension": config.max_dimension,
        },
    }


def persistence_entropy(pairs: list[tuple[float, float]]) -> float:
    """Compute persistence entropy for a dimension."""
    if not pairs:
        return 0.0
    pers = np.array([d - b for b, d in pairs if d > b])
    if len(pers) == 0:
        return 0.0
    total = pers.sum()
    if total <= 0:
        return 0.0
    probs = pers / total
    return float(-np.sum(probs * np.log(probs + 1e-12)))


def summarize_persistence(
    pairs: dict[int, list[tuple[float, float]]],
) -> dict[str, float]:
    """Compute summary statistics across all dimensions."""
    summary = {}
    for dim, dim_pairs in pairs.items():
        if not dim_pairs:
            summary[f"H{dim}_count"] = 0
            summary[f"H{dim}_max_pers"] = 0.0
            summary[f"H{dim}_mean_pers"] = 0.0
            summary[f"H{dim}_sum_pers"] = 0.0
            summary[f"H{dim}_entropy"] = 0.0
            continue
        pers = np.array([d - b for b, d in dim_pairs if d > b])
        summary[f"H{dim}_count"] = len(pers)
        summary[f"H{dim}_max_pers"] = float(np.max(pers)) if len(pers) > 0 else 0.0
        summary[f"H{dim}_mean_pers"] = float(np.mean(pers)) if len(pers) > 0 else 0.0
        summary[f"H{dim}_sum_pers"] = float(np.sum(pers)) if len(pers) > 0 else 0.0
        summary[f"H{dim}_entropy"] = persistence_entropy(dim_pairs)
    return summary
