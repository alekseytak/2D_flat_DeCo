from __future__ import annotations

from typing import Literal, Optional

import numpy as np

GeometryMode = Literal["simple", "montecarlo", "ulam"]

# ---------------------------------------------------------------------------
# Geometry generation constants
# ---------------------------------------------------------------------------
DEFAULT_NUM_POINTS: int = 64

# Simple mode
_SIMPLE_FREQ_STEP: float = 0.25
_SIMPLE_PHASE_STEP: float = 0.15
_SIMPLE_MEAN_DRIFT: float = 0.03
_DEGENERACY_EPS: float = 1e-6

# Montecarlo mode
_MC_NOISE_AMP_FRACTION: float = 0.15
_MC_FREQ_STEP: float = 0.33
_MC_PHASE_STEP: float = 0.07
_MC_MEAN_DRIFT: float = 0.02
_STD_EPS: float = 1e-12

# Ulam mode
_ULAM_SCALE_BASE: float = 0.8
_ULAM_SCALE_NOISE: float = 0.2
_ULAM_Z_FREQ: float = 0.25
_ULAM_Z_PHASE_MEAN: float = 0.1
_ULAM_Z_JITTER: float = 0.05
_ULAM_DIM_SCALE: float = 0.5


def _select_dim_from_z(z_m: np.ndarray) -> int:
    # z_M is always 8-dimensional, so 3D point clouds are appropriate.
    return 3


def generate_point_cloud_from_z(
    z_m: np.ndarray,
    *,
    mode: GeometryMode = "simple",
    num_points: int = DEFAULT_NUM_POINTS,
    random_seed: Optional[int] = None,
) -> np.ndarray:
    """
    Phase D: generate a point cloud from embedding vector `z_m`.

    Contract:
      - returns ndarray with shape (num_points, dim) where dim in {2,3}
      - deterministic given z_m and (mode, num_points, random_seed)

    Notes:
      - This is not a geometric truth model; it replaces the previous placeholder
        synthetic generator with a geometry-mode driven generator so ripser
        can operate on consistent point clouds derived from embeddings.
    """
    z = np.asarray(z_m, dtype=float).reshape(-1)
    if z.size == 0:
        raise ValueError("z_m is empty")
    if num_points <= 0:
        raise ValueError("num_points must be > 0")

    dim = _select_dim_from_z(z)
    k = min(dim, z.size)

    # Base coordinates from z components.
    basis = z[:k].astype(float, copy=False)

    if mode == "simple":
        # Deterministic param curve (circle/helix-like) anchored by basis.
        t = np.linspace(0.0, 1.0, num_points, dtype=float)

        pts = np.zeros((num_points, dim), dtype=float)
        mean_z = float(z.mean())

        # Magic numbers: frequency step=0.25 per dimension,
        # phase offset=0.15 per dimension, mean drift=0.03 per dimension
        for d in range(dim):
            a = float(basis[d]) if d < basis.size else float(mean_z)
            freq = 1.0 + _SIMPLE_FREQ_STEP * (
                d + 1
            )  # frequency increases with dimension
            phase = (
                _SIMPLE_PHASE_STEP * (d + 1) + _SIMPLE_MEAN_DRIFT * mean_z
            )  # phase offset + mean drift
            pts[:, d] = np.sin(2.0 * np.pi * freq * t + phase) * a + (mean_z / (d + 1))
        # Tiny drift to avoid degeneracy for small num_points
        pts += _DEGENERACY_EPS * np.arange(num_points, dtype=float)[:, None]
        return pts

    if mode == "montecarlo":
        # Deterministic RNG noise seeded by random_seed, mixed with z.
        seed = 0 if random_seed is None else int(random_seed)
        rng = np.random.default_rng(seed)

        # Use simple curve as "mean", then add bounded noise.
        t = np.linspace(0.0, 1.0, num_points, dtype=float)
        pts = np.zeros((num_points, dim), dtype=float)
        mean_z = float(z.mean())

        scale = float(np.std(z) + _STD_EPS)
        noise_amp = _MC_NOISE_AMP_FRACTION * scale  # noise amplitude: 15% of std dev

        for d in range(dim):
            a = float(basis[d]) if d < basis.size else float(mean_z)
            freq = 1.0 + _MC_FREQ_STEP * (d + 1)  # frequency step per dimension
            phase = (
                _MC_PHASE_STEP * (d + 1) + _MC_MEAN_DRIFT * mean_z
            )  # phase offset + mean drift
            mean_curve = np.sin(2.0 * np.pi * freq * t + phase) * a + (mean_z / (d + 2))
            pts[:, d] = mean_curve + noise_amp * rng.normal(
                loc=0.0, scale=1.0, size=num_points
            )

        pts += _DEGENERACY_EPS * np.arange(num_points, dtype=float)[:, None]
        return pts

    if mode == "ulam":
        # Ulam spiral-inspired sampling with embedding-driven drift.
        # Build points on integer grid in a deterministic manner, then scale/shift by z.
        # This yields structured "filament" point clouds different from the curve modes.
        seed = 0 if random_seed is None else int(random_seed)
        rng = np.random.default_rng(seed)

        # Create a 2D Ulam spiral ordering then lift to 3D if needed.
        coords = [(0, 0)]
        step_len = 1
        x, y = 0, 0
        direction_idx = 0
        # Directions: right, up, left, down
        dirs = [(1, 0), (0, 1), (-1, 0), (0, -1)]

        while len(coords) < num_points:
            dx, dy = dirs[direction_idx % 4]
            for _ in range(step_len):
                x += dx
                y += dy
                coords.append((x, y))
                if len(coords) >= num_points:
                    break
            direction_idx += 1
            if direction_idx % 2 == 0:
                step_len += 1

        xy = np.asarray(coords[:num_points], dtype=float)

        # Normalize grid to [-1,1]
        xy -= xy.mean(axis=0, keepdims=True)
        max_abs = float(np.max(np.abs(xy)) + _STD_EPS)
        xy = xy / max_abs

        pts = np.zeros((num_points, dim), dtype=float)
        pts[:, 0] = xy[:, 0]
        pts[:, 1] = xy[:, 1]

        mean_z = float(z.mean())
        scale_xy = float(np.tanh(mean_z) + 1.0) * (
            _ULAM_SCALE_BASE + _ULAM_SCALE_NOISE * rng.random()
        )  # scale: tanh(mean) + 0.8 ± 0.2 noise
        pts[:, 0] *= scale_xy
        pts[:, 1] *= scale_xy

        if dim == 3:
            # Z-lift: sinusoidal projection with 5% jitter, scaled by (dim + 0.5)
            a = float(basis[2]) if basis.size >= 3 else mean_z
            proj = pts[:, 0] * (basis[0] if basis.size >= 1 else mean_z) + pts[:, 1] * (
                basis[1] if basis.size >= 2 else mean_z
            )
            z_lift = (
                np.sin(
                    2.0
                    * np.pi
                    * (_ULAM_DIM_SCALE + proj / (np.std(z) + _STD_EPS))
                    * _ULAM_Z_FREQ
                    + _ULAM_Z_PHASE_MEAN * mean_z
                )
                * a
            )
            z_lift += (
                _ULAM_Z_JITTER
                * (float(np.std(z)) + _STD_EPS)
                * rng.normal(size=num_points)
            )  # 5% jitter
            pts[:, 2] = z_lift / (dim + _ULAM_DIM_SCALE)

        pts += _DEGENERACY_EPS * np.arange(num_points, dtype=float)[:, None]
        return pts

    raise ValueError(f"Unknown geometry mode: {mode}")
