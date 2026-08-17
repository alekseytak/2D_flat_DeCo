import json
import time
from pathlib import Path

import numpy as np

from unda_kem_materials_lab.tda.backend import run_tda_backend
from unda_kem_materials_lab.tda.geometry import generate_point_cloud_from_z


def benchmark_ph(
    n_materials: int = 100,
    n_points: int = 256,
    max_radius: float = 1.0,
    max_dimension: int = 2,
    backend: str = "placeholder",
    geometry_mode: str = "montecarlo",
) -> dict:
    rng = np.random.default_rng(42)
    dim = 3

    results = []
    total_start = time.perf_counter()

    for i in range(n_materials):
        z_m = rng.standard_normal(dim)
        pts = generate_point_cloud_from_z(
            z_m, mode=geometry_mode, num_points=n_points, random_seed=i
        )

        start = time.perf_counter()
        result = run_tda_backend(
            points=pts,
            max_radius=max_radius,
            max_dimension=max_dimension,
            backend=backend,
        )
        elapsed = time.perf_counter() - start

        results.append(
            {
                "material_idx": i,
                "elapsed_seconds": round(elapsed, 4),
                "betti0": result.betti0,
                "betti1": result.betti1,
                "betti2": result.betti2,
            }
        )

    total_elapsed = time.perf_counter() - total_start

    per_material = [r["elapsed_seconds"] for r in results]
    summary = {
        "n_materials": n_materials,
        "n_points": n_points,
        "backend": backend,
        "geometry_mode": geometry_mode,
        "total_seconds": round(total_elapsed, 4),
        "per_material_seconds": {
            "mean": round(float(np.mean(per_material)), 4),
            "median": round(float(np.median(per_material)), 4),
            "p95": round(float(np.percentile(per_material, 95)), 4),
            "p99": round(float(np.percentile(per_material, 99)), 4),
            "min": round(float(np.min(per_material)), 4),
            "max": round(float(np.max(per_material)), 4),
        },
        "results": results,
    }
    return summary


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(
        description="Benchmark TDA persistence homology CPU time."
    )
    parser.add_argument(
        "--n-materials",
        type=int,
        default=100,
        help="Number of materials to benchmark.",
    )
    parser.add_argument(
        "--n-points",
        type=int,
        default=256,
        help="Number of points per material.",
    )
    parser.add_argument(
        "--max-radius",
        type=float,
        default=1.0,
        help="Maximum radius for persistence computation.",
    )
    parser.add_argument(
        "--max-dimension",
        type=int,
        default=2,
        help="Maximum homology dimension.",
    )
    parser.add_argument(
        "--backend",
        type=str,
        default="placeholder",
        choices=["placeholder", "ripser_cpu", "ripser_gpu"],
        help="TDA backend to benchmark.",
    )
    parser.add_argument(
        "--geometry-mode",
        type=str,
        default="montecarlo",
        choices=["simple", "montecarlo", "ulam"],
        help="Geometry generation mode.",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output JSON file path.",
    )
    args = parser.parse_args()

    summary = benchmark_ph(
        n_materials=args.n_materials,
        n_points=args.n_points,
        max_radius=args.max_radius,
        max_dimension=args.max_dimension,
        backend=args.backend,
        geometry_mode=args.geometry_mode,
    )

    print(json.dumps(summary["per_material_seconds"], indent=2))
    print(
        f"Total: {summary['total_seconds']}s "
        f"for {args.n_materials} materials x {args.n_points} pts"
    )

    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(f"Full results written to {out}")


if __name__ == "__main__":
    main()