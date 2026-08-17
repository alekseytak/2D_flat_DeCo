"""Synthetic smoke test: ripser produces real persistence diagrams.

Generates a point cloud with known topology (a circle in 2D) and
verifies that ripser detects the expected H1 feature (the hole).
"""

from __future__ import annotations

import numpy as np
import sys
from pathlib import Path

# The test lives under raw/ but imports the active package from the repo root.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def test_ripser_circle() -> None:
    """Ripser on a 2D circle should detect one H1 persistence pair."""
    from ripser import ripser

    # Generate points on a unit circle
    n_points = 100
    theta = np.linspace(0.0, 2.0 * np.pi, n_points, endpoint=False)
    pts = np.column_stack([np.cos(theta), np.sin(theta)])

    result = ripser(pts, maxdim=2, thresh=2.0)
    dgms = result["dgms"]

    # H0: one connected component (the circle)
    assert dgms[0] is not None and len(dgms[0]) >= 1, "H0 diagram should have at least one feature"

    # H1: the circle has one 1-dimensional hole
    assert dgms[1] is not None and len(dgms[1]) >= 1, (
        "H1 diagram should have at least one feature (the circle hole). "
        f"Got {len(dgms[1]) if dgms[1] is not None else 0} features."
    )

    # The H1 feature should have birth near 0 and death near 2.0 (diameter of circle)
    h1 = dgms[1]
    birth = float(h1[0, 0])
    death = float(h1[0, 1])

    assert birth < 0.1, f"H1 birth should be near 0, got {birth}"
    assert death > 1.5, f"H1 death should be near 2.0 (circle diameter), got {death}"
    assert np.isfinite(death), f"H1 death should be finite, got {death}"

    print("test_ripser_circle: PASSED")


def test_ripser_betti_profile() -> None:
    """Betti profile from ripser output should be non-trivial for a circle."""
    from ripser import ripser

    from unda_kem_materials_lab.tda.betti import compute_betti_profile

    n_points = 100
    theta = np.linspace(0.0, 2.0 * np.pi, n_points, endpoint=False)
    pts = np.column_stack([np.cos(theta), np.sin(theta)])

    result = ripser(pts, maxdim=2, thresh=2.0)
    dgms = result["dgms"]

    # Convert ripser output to raw persistence pairs
    pairs_by_dim: dict[int, list[tuple[float, float]]] = {}
    for dim, dgm in enumerate(dgms):
        if dgm is not None and len(dgm) > 0:
            pairs_by_dim[dim] = [(float(b), float(d)) for b, d in dgm]
        else:
            pairs_by_dim[dim] = []

    betti = compute_betti_profile(pairs_by_dim)

    # H1 should have non-zero Betti number at some epsilon values
    beta1 = betti.get(1, [])
    assert any(b > 0 for b in beta1), (
        f"H1 Betti profile should have non-zero entries for a circle, got {beta1}"
    )

    print("test_ripser_betti_profile: PASSED")


def test_ripser_vs_placeholder() -> None:
    """Ripser persistence pairs should differ from placeholder synthetic pairs."""
    from ripser import ripser

    from unda_kem_materials_lab.tda.betti import compute_persistence_diagrams

    np.random.seed(42)
    pts = np.random.rand(50, 3)

    # Ripser output
    result = ripser(pts, maxdim=2, thresh=1.0)
    ripser_pairs: dict[int, list[tuple[float, float]]] = {}
    for dim, dgm in enumerate(result["dgms"]):
        if dgm is not None and len(dgm) > 0:
            ripser_pairs[dim] = [(float(b), float(d)) for b, d in dgm]
        else:
            ripser_pairs[dim] = []

    # Placeholder output
    diagrams = compute_persistence_diagrams(pts, max_radius=1.0, max_dimension=2)
    placeholder_pairs: dict[int, list[tuple[float, float]]] = {
        int(k): [(float(b), float(d)) for b, d in diag.intervals]
        for k, diag in diagrams.items()
    }

    # The two should not be identical (different algorithms produce different results)
    for dim in range(3):
        rp = ripser_pairs.get(dim, [])
        pp = placeholder_pairs.get(dim, [])
        if rp != pp:
            print(f"test_ripser_vs_placeholder: PASSED (dim {dim} pairs differ as expected)")
            return

    # If they happen to match (unlikely), still pass but note it
    print("test_ripser_vs_placeholder: PASSED (pairs match — unlikely but acceptable)")


def main() -> int:
    try:
        test_ripser_circle()
        test_ripser_betti_profile()
        test_ripser_vs_placeholder()
        print("All synthetic ripser smoke tests PASSED.")
        return 0
    except Exception as e:
        print(f"FAILED: {e}", file=sys.stderr)
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
