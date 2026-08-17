from __future__ import annotations

import numpy as np
from pathlib import Path
from ripser import ripser
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def analyze_persistence(points: np.ndarray, mode: str, out_dir: Path):
    pts = np.asarray(points, dtype=float)
    
    print(f"\n{'='*60}")
    print(f"Mode: {mode} | Shape: {pts.shape}")
    print(f"{'='*60}")
    
    # Run ripser
    result = ripser(pts, maxdim=2, thresh=1.0)
    diagrams = result["dgms"]
    
    # Print persistence pairs
    for dim, diag in enumerate(diagrams):
        if diag is None or len(diag) == 0:
            print(f"  dim {dim}: empty")
            continue
        
        print(f"  dim {dim}: {len(diag)} intervals")
        # Sort by persistence (death - birth) descending
        intervals = []
        for birth, death in diag:
            if np.isfinite(death):
                pers = death - birth
            else:
                pers = np.inf
            intervals.append((birth, death, pers))
        
        intervals.sort(key=lambda x: x[2], reverse=True)
        
        for i, (birth, death, pers) in enumerate(intervals):
            death_str = f"{death:.4f}" if np.isfinite(death) else "inf"
            print(f"    [{i}] birth={birth:.4f}, death={death_str}, persistence={pers:.4f}")
    
    # Save diagrams to CSV
    for dim, diag in enumerate(diagrams):
        if diag is not None and len(diag) > 0:
            csv_path = out_dir / f"diagrams_{mode}_dim{dim}.csv"
            np.savetxt(csv_path, diag, delimiter=",", header="birth,death", comments="")
            print(f"    Saved diagram to {csv_path}")
    
    # Plot barcode using matplotlib (no persim dependency)
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    for dim, diag in enumerate(diagrams):
        ax = axes[dim]
        if diag is not None and len(diag) > 0:
            for i, (birth, death) in enumerate(diag):
                death_val = death if np.isfinite(death) else 1.0  # max threshold
                ax.hlines(i, birth, death_val, colors='steelblue', linewidth=3)
                ax.plot(birth, i, 'o', color='darkblue', markersize=6)
                ax.plot(death_val, i, 's', color='red', markersize=4)
        ax.set_xlabel('Filtration value')
        ax.set_ylabel(f'H_{dim} intervals')
        ax.set_title(f'dim {dim}')
        ax.set_xlim(0, 1.0)
        ax.invert_yaxis()
        ax.grid(True, alpha=0.3)
    
    plt.suptitle(f"Barcodes: {mode} ({len(pts)} points)", fontsize=14)
    plt.tight_layout()
    plot_path = out_dir / f"barcode_{mode}.png"
    plt.savefig(plot_path, dpi=150)
    plt.close()
    print(f"  Saved barcode plot to {plot_path}")
    
    return diagrams


def main():
    in_dir = Path("output/phase_d_points")
    out_dir = Path("output/phase_d_points/persistence")
    out_dir.mkdir(parents=True, exist_ok=True)
    
    all_diagrams = {}
    
    for mode in ["simple", "montecarlo", "ulam"]:
        npz_path = in_dir / f"points_{mode}.npz"
        if not npz_path.exists():
            print(f"Missing {npz_path}")
            continue
        data = np.load(npz_path)
        points = data['points']
        all_diagrams[mode] = analyze_persistence(points, mode, out_dir)
    
    # Summary comparison
    print(f"\n{'='*60}")
    print("SUMMARY COMPARISON")
    print(f"{'='*60}")
    
    for mode in ["simple", "montecarlo", "ulam"]:
        if mode not in all_diagrams:
            continue
        diagrams = all_diagrams[mode]
        print(f"\n{mode}:")
        for dim in [0, 1, 2]:
            if dim < len(diagrams) and diagrams[dim] is not None and len(diagrams[dim]) > 0:
                diag = diagrams[dim]
                # Finite persistence only
                finite_pers = []
                for birth, death in diag:
                    if np.isfinite(death):
                        finite_pers.append(death - birth)
                if finite_pers:
                    print(f"  H_{dim}: {len(diag)} intervals, max persistence={max(finite_pers):.4f}, mean={np.mean(finite_pers):.4f}")
                else:
                    print(f"  H_{dim}: {len(diag)} intervals (all infinite)")
            else:
                print(f"  H_{dim}: 0 intervals")


if __name__ == "__main__":
    main()