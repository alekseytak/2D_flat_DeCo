from __future__ import annotations

import numpy as np
from pathlib import Path

from unda_kem_materials_lab.tda.geometry import generate_point_cloud_from_z


def main():
    out_dir = Path("output/phase_d_points")
    out_dir.mkdir(parents=True, exist_ok=True)

    # Use real embedding from smoke data
    z_m = np.array([0.1, 0.2, 0.3, 0.4], dtype=float)

    for mode, n in [("simple", 32), ("montecarlo", 64), ("ulam", 64)]:
        points = generate_point_cloud_from_z(
            z_m=z_m,
            mode=mode,
            num_points=n,
            random_seed=0,
        )
        csv_path = out_dir / f"points_{mode}.csv"
        np.savetxt(csv_path, points, delimiter=",")
        print(f"Saved {points.shape[0]} points ({points.shape[1]}D) to {csv_path}")

        # Also save as NPZ for easy loading
        npz_path = out_dir / f"points_{mode}.npz"
        np.savez(npz_path, points=points)
        print(f"Saved NPZ to {npz_path}")


if __name__ == "__main__":
    main()