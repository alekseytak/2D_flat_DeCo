#!/usr/bin/env python3
"""
Task 1: Extract TDA features for all 5270 materials using ripser.
Uses montecarlo geometry mode with 256 points for better H2 capture.
Processes in chunks and saves incrementally.
"""

import pandas as pd
import numpy as np
import json
from pathlib import Path
from joblib import Parallel, delayed
from ripser import ripser
import warnings
warnings.filterwarnings("ignore")

# Import the geometry generation
from unda_kem_materials_lab.tda.geometry import generate_point_cloud_from_z

repo_root = Path(__file__).resolve().parent
output_path = repo_root / "data" / "tda_6500" / "tda_6500_pivot.csv"

def extract_ph_features(points: np.ndarray, max_radius: float = 1.5, max_dim: int = 2) -> dict:
    """Run ripser and return flat feature dict."""
    dgms = ripser(points, maxdim=max_dim, thresh=max_radius)["dgms"]
    feats = {}
    for dim, dgm in enumerate(dgms):
        arr = np.asarray(dgm) if dgm is not None else np.zeros((0, 2))
        finite = arr[np.isfinite(arr[:, 1])]
        if len(finite):
            pers = finite[:, 1] - finite[:, 0]
            feats[f"H{dim}_count"] = len(finite)
            feats[f"H{dim}_max_pers"] = float(pers.max())
            feats[f"H{dim}_mean_pers"] = float(pers.mean())
            feats[f"H{dim}_sum_pers"] = float(pers.sum())
            idx = pers.argmax()
            feats[f"H{dim}_longest_birth"] = float(finite[idx, 0])
            feats[f"H{dim}_longest_death"] = float(finite[idx, 1])
            feats[f"H{dim}_longest_pers"] = float(pers[idx])
        else:
            for k in ["count", "max_pers", "mean_pers", "sum_pers", "longest_birth", "longest_death", "longest_pers"]:
                feats[f"H{dim}_{k}"] = 0.0
    return feats


def process_material(row) -> dict:
    """Process a single material row."""
    mat_id = row['material_id']
    z_M = row['z_M_parsed']
    flatness = row['flatness_score']
    binary_flat = row['binary_flat']
    space_group = row['space_group']
    formula = row['formula']
    source_db = row['source_db']
    s_flat = row['s_flat_original']
    
    # Generate point cloud
    pts = generate_point_cloud_from_z(
        np.array(z_M),
        mode="montecarlo",
        num_points=256,
        random_seed=42
    )
    
    # Extract PH features
    feats = extract_ph_features(pts, max_radius=1.5, max_dim=2)
    
    # Add metadata
    feats.update({
        'material_id': mat_id,
        'source_db': source_db,
        's_flat': s_flat,
        'flatness_score': flatness,
        'binary_flat': binary_flat,
        'space_group': space_group,
        'formula': formula,
    })
    return feats


def process_chunk(chunk_data: list) -> list:
    """Process a chunk of materials."""
    results = []
    for row in chunk_data:
        try:
            results.append(process_material(row))
        except Exception as e:
            print(f"Error processing {row['material_id']}: {e}")
    return results


def main():
    # Load merged data
    df = pd.read_csv(repo_root / "data" / "tda_6500" / "merged_6500.csv")
    df['z_M_parsed'] = df['z_M_parsed'].apply(json.loads)
    
    print(f"Processing {len(df)} materials...")
    
    # Split into chunks
    n_jobs = 8
    chunk_size = max(1, len(df) // (n_jobs * 2))
    chunks = [df.iloc[i:i+chunk_size] for i in range(0, len(df), chunk_size)]
    
    print(f"Split into {len(chunks)} chunks of ~{chunk_size} materials each")
    
    # Process first chunk to get columns
    first_chunk = chunks[0].to_dict('records')
    first_results = process_chunk(first_chunk)
    
    # Write header + first chunk
    results_df = pd.DataFrame(first_results)
    results_df.to_csv(output_path, index=False, mode='w')
    print(f"Saved first chunk: {len(first_results)} rows")
    
    # Process remaining chunks and append
    for i, chunk in enumerate(chunks[1:], 1):
        chunk_data = chunk.to_dict('records')
        chunk_results = process_chunk(chunk_data)
        chunk_df = pd.DataFrame(chunk_results)
        chunk_df.to_csv(output_path, index=False, mode='a', header=False)
        print(f"Saved chunk {i+1}/{len(chunks)}: {len(chunk_results)} rows (total so far: {len(first_results) + sum(len(c) for c in chunks[1:i+1])})")
    
    print(f"\nDone! Saved all {len(df)} rows to {output_path}")


if __name__ == "__main__":
    import pandas as pd
    main()