from __future__ import annotations

import numpy as np
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def plot_points(points: np.ndarray, mode: str, out_dir: Path):
    pts = np.asarray(points, dtype=float)
    if pts.ndim != 2 or pts.shape[1] < 2:
        return

    fig = plt.figure(figsize=(10, 10))
    if pts.shape[1] >= 3:
        ax = fig.add_subplot(111, projection='3d')
        sc = ax.scatter(pts[:, 0], pts[:, 1], pts[:, 2], c=np.arange(len(pts)), cmap='viridis', s=30)
        ax.set_xlabel('X')
        ax.set_ylabel('Y')
        ax.set_zlabel('Z')
        ax.set_title(f"Geometry mode: {mode} ({len(pts)} pts, 3D)")
        plt.colorbar(sc, ax=ax, label='point index')
    else:
        ax = fig.add_subplot(111)
        sc = ax.scatter(pts[:, 0], pts[:, 1], c=np.arange(len(pts)), cmap='viridis', s=50)
        ax.set_xlabel('X')
        ax.set_ylabel('Y')
        ax.set_title(f"Geometry mode: {mode} ({len(pts)} pts, 2D)")
        plt.colorbar(sc, ax=ax, label='point index')
        ax.set_aspect('equal', adjustable='box')

    out_path = out_dir / f"points_{mode}.png"
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()
    print(f"Saved plot to {out_path}")


def main():
    in_dir = Path("output/phase_d_points")
    out_dir = Path("output/phase_d_points/plots")
    out_dir.mkdir(parents=True, exist_ok=True)

    for mode in ["simple", "montecarlo", "ulam"]:
        npz_path = in_dir / f"points_{mode}.npz"
        if not npz_path.exists():
            print(f"Missing {npz_path}")
            continue
        data = np.load(npz_path)
        points = data['points']
        plot_points(points, mode, out_dir)


if __name__ == "__main__":
    main()