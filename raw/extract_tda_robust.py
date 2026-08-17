#!/usr/bin/env python3
"""
Task 1: Extract TDA features for all 5270 materials using ripser.
Processes in batches with checkpointing for resilience.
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
checkpoint_path = repo_root / "data" / "tda_6500" / "checkpoint.json"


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


def process_one(row: dict) -> dict:
    """Process a single material row."""
    try:
        mat_id = row['material_id']
        z_M = row['z_M_parsed']
        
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
            'source_db': row['source_db'],
            's_flat': row['s_flat_original'],
            'flatness_score': row['flatness_score'],
            'binary_flat': row['binary_flat'],
            'space_group': row['space_group'],
            'formula': row['formula'],
        })
        return feats
    except Exception as e:
        print(f"Error processing {row.get('material_id', 'unknown')}: {e}")
        return None


def load_checkpoint():
    if checkpoint_path.exists():
        with open(checkpoint_path) as f:
            return json.load(f)
    return {"completed": 0}


def save_checkpoint(completed):
    with open(checkpoint_path, 'w') as f:
        json.dump({"completed": completed}, f)


def main():
    # Load merged data
    df = pd.read_csv(repo_root / "data" / "tda_6500" / "merged_6500.csv")
    df['z_M_parsed'] = df['z_M_parsed'].apply(json.loads)
    data = df.to_dict('records')
    
    # Load checkpoint
    checkpoint = load_checkpoint()
    start_idx = checkpoint.get("completed", 0)
    print(f"Resuming from index {start_idx} / {len(data)}")
    
    if start_idx >= len(data):
        print("Already complete!")
        return
    
    # Process in batches
    batch_size = 50
    total = len(data)
    
    for batch_start in range(start_idx, total, batch_size):
        batch_end = min(batch_start + batch_size, total)
        batch = data[batch_start:batch_end]
        
        print(f"\nBatch {batch_start//batch_size + 1}: rows {batch_start}-{batch_end-1} ({batch_end}/{total})")
        
        # Process in parallel
        results = Parallel(n_jobs=4, verbose=0)(
            delayed(process_one)(row) for row in batch
        )
        
        # Filter valid results
        valid_results = [r for r in results if r is not None]
        
        if valid_results:
            batch_df = pd.DataFrame(valid_results)
            # Append to CSV
            mode = 'a' if output_path.exists() else 'w'
            header = not output_path.exists()
            batch_df.to_csv(output_path, index=False, mode=mode, header=header)
            total_rows = len(pd.read_csv(output_path)) if output_path.exists() else 0
            print(f"  Saved {len(valid_results)} rows (total: {total_rows})")
        
        # Update checkpoint
        save_checkpoint(batch_end)
    
    # Final count
    final_df = pd.read_csv(output_path)
    print(f"\nDone! Final count: {len(final_df)} rows")
    print(f"Columns: {list(final_df.columns)}")


if __name__ == "__main__":
    main()