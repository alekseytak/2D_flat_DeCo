#!/usr/bin/env python3
"""
Mass TDA analysis on all 244 materials from 2DMatPedia flat-band dataset.

Loads:
- Fingerprints: 5.Sublattice_extraction_and_vectorization/244_fingerprint_reduced_lattice_DOS_only_flatmaterials.json
- Flatness scores: 4.Compound_flatness_calculation/All_mat_new_test_score_with_horz_flat_index.csv

For each material, generates point clouds for 3 geometry modes (simple, montecarlo, ulam)
and computes persistent homology (H0, H1, H2) using ripser.

Outputs:
- data/tda_244_results.csv — per-material TDA features
- data/tda_244_summary.json — aggregated statistics
"""

from __future__ import annotations

import json
import numpy as np
import pandas as pd
from pathlib import Path
from ripser import ripser
from tqdm import tqdm
import warnings
warnings.filterwarnings("ignore")


def load_fingerprints(json_path: Path) -> dict:
    """Load 244 fingerprints from JSON."""
    print(f"Loading fingerprints from {json_path}...")
    with open(json_path, 'r') as f:
        data = json.load(f)
    print(f"  Loaded {len(data)} materials")
    return data


def load_flatness_scores(csv_path: Path) -> pd.DataFrame:
    """Load flatness scores and metadata from CSV."""
    print(f"Loading flatness scores from {csv_path}...")
    df = pd.read_csv(csv_path)
    print(f"  Loaded {len(df)} rows")
    print(f"  Columns: {list(df.columns)}")
    return df


def fingerprint_to_vector(fp: list, target_dim: int = 32) -> np.ndarray:
    """
    Convert 244-dim fingerprint to a smaller vector for point cloud generation.
    Uses PCA-like projection: take first target_dim components, or random projection.
    """
    arr = np.array(fp, dtype=float)
    if len(arr) <= target_dim:
        return arr
    # Use stride sampling to preserve global structure
    stride = len(arr) // target_dim
    indices = np.arange(0, len(arr), stride)[:target_dim]
    return arr[indices]


def generate_point_cloud(z_m: np.ndarray, mode: str, num_points: int, random_seed: int = 42) -> np.ndarray:
    """Generate point cloud using the same logic as tda/geometry.py."""
    z = np.asarray(z_m, dtype=float).reshape(-1)
    if z.size == 0:
        raise ValueError("z_m is empty")
    if num_points <= 0:
        raise ValueError("num_points must be > 0")

    # Select dimension: 2D for small vectors, 3D for larger
    dim = 2 if z.size <= 2 else 3
    k = min(dim, z.size)
    basis = z[:k].astype(float, copy=False)
    mean_z = float(z.mean())
    std_z = float(np.std(z) + 1e-12)

    if mode == "simple":
        t = np.linspace(0.0, 1.0, num_points, dtype=float)
        pts = np.zeros((num_points, dim), dtype=float)
        for d in range(dim):
            a = float(basis[d]) if d < basis.size else mean_z
            freq = 1.0 + 0.25 * (d + 1)
            phase = 0.15 * (d + 1) + 0.03 * mean_z
            pts[:, d] = np.sin(2.0 * np.pi * freq * t + phase) * a + (mean_z / (d + 1))
        pts += 1e-6 * np.arange(num_points, dtype=float)[:, None]
        return pts

    elif mode == "montecarlo":
        rng = np.random.default_rng(random_seed)
        t = np.linspace(0.0, 1.0, num_points, dtype=float)
        pts = np.zeros((num_points, dim), dtype=float)
        noise_amp = 0.15 * std_z
        for d in range(dim):
            a = float(basis[d]) if d < basis.size else mean_z
            freq = 1.0 + 0.33 * (d + 1)
            phase = 0.07 * (d + 1) + 0.02 * mean_z
            mean_curve = np.sin(2.0 * np.pi * freq * t + phase) * a + (mean_z / (d + 2))
            pts[:, d] = mean_curve + noise_amp * rng.normal(loc=0.0, scale=1.0, size=num_points)
        pts += 1e-6 * np.arange(num_points, dtype=float)[:, None]
        return pts

    elif mode == "ulam":
        rng = np.random.default_rng(random_seed)
        # Generate Ulam spiral
        coords = [(0, 0)]
        step_len = 1
        x, y = 0, 0
        direction_idx = 0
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
        xy -= xy.mean(axis=0, keepdims=True)
        max_abs = float(np.max(np.abs(xy)) + 1e-12)
        xy = xy / max_abs

        pts = np.zeros((num_points, dim), dtype=float)
        pts[:, 0] = xy[:, 0]
        pts[:, 1] = xy[:, 1]

        scale_xy = float(np.tanh(mean_z) + 1.0) * (0.8 + 0.2 * rng.random())
        pts[:, 0] *= scale_xy
        pts[:, 1] *= scale_xy

        if dim == 3:
            a = float(basis[2]) if basis.size >= 3 else mean_z
            proj = (pts[:, 0] * (basis[0] if basis.size >= 1 else mean_z) + 
                    pts[:, 1] * (basis[1] if basis.size >= 2 else mean_z))
            z_lift = np.sin(2.0 * np.pi * (0.5 + proj / (std_z + 1e-12)) * 0.25 + 0.1 * mean_z) * a
            z_lift += 0.05 * std_z * rng.normal(size=num_points)
            pts[:, 2] = z_lift / (dim + 0.5)

        pts += 1e-6 * np.arange(num_points, dtype=float)[:, None]
        return pts

    else:
        raise ValueError(f"Unknown geometry mode: {mode}")


def compute_persistence_features(points: np.ndarray, max_radius: float = 1.0, max_dimension: int = 2) -> dict:
    """Compute persistence diagram features using ripser."""
    result = ripser(points, maxdim=max_dimension, thresh=max_radius)
    diagrams = result["dgms"]

    features = {
        "points_count": len(points),
        "dim": points.shape[1],
    }

    for dim in range(max_dimension + 1):
        if dim < len(diagrams) and diagrams[dim] is not None and len(diagrams[dim]) > 0:
            diag = diagrams[dim]
            # Filter finite deaths
            finite = diag[np.isfinite(diag[:, 1])]
            if len(finite) > 0:
                births = finite[:, 0]
                deaths = finite[:, 1]
                persistences = deaths - births
                features[f"H{dim}_num_intervals"] = len(diag)
                features[f"H{dim}_num_finite"] = len(finite)
                features[f"H{dim}_max_persistence"] = float(np.max(persistences))
                features[f"H{dim}_mean_persistence"] = float(np.mean(persistences))
                features[f"H{dim}_sum_persistence"] = float(np.sum(persistences))
                features[f"H{dim}_max_birth"] = float(np.max(births))
                features[f"H{dim}_max_death"] = float(np.max(deaths))
                # Longest-lived interval (most significant topological feature)
                idx_max = np.argmax(persistences)
                features[f"H{dim}_longest_birth"] = float(births[idx_max])
                features[f"H{dim}_longest_death"] = float(deaths[idx_max])
                features[f"H{dim}_longest_persistence"] = float(persistences[idx_max])
            else:
                features[f"H{dim}_num_intervals"] = len(diag)
                features[f"H{dim}_num_finite"] = 0
                for k in ["max_persistence", "mean_persistence", "sum_persistence", 
                          "max_birth", "max_death", "longest_birth", "longest_death", "longest_persistence"]:
                    features[f"H{dim}_{k}"] = 0.0
        else:
            features[f"H{dim}_num_intervals"] = 0
            features[f"H{dim}_num_finite"] = 0
            for k in ["max_persistence", "mean_persistence", "sum_persistence", 
                      "max_birth", "max_death", "longest_birth", "longest_death", "longest_persistence"]:
                features[f"H{dim}_{k}"] = 0.0

    return features


def main():
    repo_root = Path(__file__).resolve().parent
    
    # Input files
    fp_path = repo_root / "5.Sublattice_extraction_and_vectorization" / "244_fingerprint_reduced_lattice_DOS_only_flatmaterials.json"
    flatness_path = repo_root / "4.Compound_flatness_calculation" / "All_mat_new_test_score_with_horz_flat_index.csv"
    
    # Output directory
    out_dir = repo_root / "data" / "tda_244"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Load data
    fingerprints = load_fingerprints(fp_path)
    flatness_df = load_flatness_scores(flatness_path)

    # Build lookup for flatness scores
    flatness_lookup = {}
    for _, row in flatness_df.iterrows():
        mat_id = row['ID']
        flatness_lookup[mat_id] = {
            'flatness_score': row['flatness_score'],
            'horz_flat_seg': row['horz_flat_seg'],
            'formula': row['formula'],
            'space_group': row['space_group'],
            'binary_flatness': row['binary_flatness'],
            'band_gap': row['band_gap'],
            'exfoliation_eg': row['exfoliation_eg'],
            'decomp_eng': row['decomp_eng'],
        }

    # Configuration
    modes = ["simple", "montecarlo", "ulam"]
    num_points_map = {"simple": 32, "montecarlo": 64, "ulam": 64}
    max_radius = 1.0
    max_dimension = 2
    random_seed = 42

    all_results = []

    print(f"\nProcessing {len(fingerprints)} materials...")
    for mat_id, fp_data in tqdm(fingerprints.items(), desc="Materials"):
        if "structure_fingerprint" not in fp_data:
            continue
        
        fp = fp_data["structure_fingerprint"]
        sublattice = fp_data.get("sublattice_element", "")
        
        # Convert fingerprint to embedding vector
        z_m = fingerprint_to_vector(fp, target_dim=32)
        
        # Get flatness metadata
        meta = flatness_lookup.get(mat_id, {})
        
        row_base = {
            "material_id": mat_id,
            "sublattice_element": sublattice,
            "flatness_score": meta.get('flatness_score', np.nan),
            "horz_flat_seg": meta.get('horz_flat_seg', np.nan),
            "formula": meta.get('formula', ''),
            "space_group": meta.get('space_group', ''),
            "binary_flatness": meta.get('binary_flatness', np.nan),
            "band_gap": meta.get('band_gap', np.nan),
            "exfoliation_eg": meta.get('exfoliation_eg', np.nan),
            "decomp_eng": meta.get('decomp_eng', np.nan),
        }

        for mode in modes:
            n_pts = num_points_map[mode]
            try:
                points = generate_point_cloud(z_m, mode=mode, num_points=n_pts, random_seed=random_seed)
                tda_features = compute_persistence_features(points, max_radius, max_dimension)
                
                row = row_base.copy()
                row["geometry_mode"] = mode
                row.update({f"{mode}_{k}": v for k, v in tda_features.items()})
                all_results.append(row)
                
            except Exception as e:
                print(f"  Error processing {mat_id} [{mode}]: {e}")
                row = row_base.copy()
                row["geometry_mode"] = mode
                row["error"] = str(e)
                all_results.append(row)

    # Save results
    results_df = pd.DataFrame(all_results)
    out_csv = out_dir / "tda_244_results.csv"
    results_df.to_csv(out_csv, index=False)
    print(f"\nSaved {len(results_df)} rows to {out_csv}")

    # Also save as JSON for easier nested access
    out_json = out_dir / "tda_244_results.json"
    results_df.to_json(out_json, orient="records", indent=2)
    print(f"Saved JSON to {out_json}")

    # Quick summary statistics
    print("\n=== SUMMARY ===")
    for mode in modes:
        mode_df = results_df[results_df["geometry_mode"] == mode]
        print(f"\n{mode.upper()} ({len(mode_df)} materials):")
        if "H1_max_persistence" in mode_df.columns:
            print(f"  H1 max persistence: mean={mode_df['H1_max_persistence'].mean():.4f}, "
                  f"std={mode_df['H1_max_persistence'].std():.4f}, "
                  f"max={mode_df['H1_max_persistence'].max():.4f}")
            print(f"  H1 num intervals: mean={mode_df['H1_num_intervals'].mean():.1f}, "
                  f"max={mode_df['H1_num_intervals'].max()}")
            print(f"  H1 sum persistence: mean={mode_df['H1_sum_persistence'].mean():.4f}")

    # Correlation with flatness_score
    print("\n=== CORRELATION WITH FLATNESS_SCORE ===")
    for mode in modes:
        mode_df = results_df[results_df["geometry_mode"] == mode].dropna(subset=["flatness_score"])
        if len(mode_df) > 10:
            for feat in ["H1_max_persistence", "H1_num_intervals", "H1_sum_persistence", "H1_mean_persistence"]:
                if feat in mode_df.columns:
                    corr = mode_df["flatness_score"].corr(mode_df[feat])
                    print(f"  {mode}: flatness_score vs {feat} = {corr:.4f}")

    print("\nDone!")


if __name__ == "__main__":
    main()