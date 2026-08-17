#!/usr/bin/env python3
"""
Task 1: Merge full 6500 dataset and prepare for TDA extraction.
"""

import pandas as pd
import numpy as np
import ast
from pathlib import Path

repo_root = Path(__file__).resolve().parent

# Load the two main data sources
flatness_df = pd.read_csv(repo_root / "4.Compound_flatness_calculation/All_mat_new_test_score_with_horz_flat_index.csv")
embeddings_df = pd.read_csv(repo_root / "all_flatness_inferred_from_colab.csv")

print(f"Flatness data: {len(flatness_df)} rows")
print(f"Embeddings data: {len(embeddings_df)} rows")

# Check columns
print(f"Flatness columns: {list(flatness_df.columns)}")
print(f"Embeddings columns: {list(embeddings_df.columns)}")

# Merge on material_id (ID in flatness, material_id in embeddings)
# First, let's check the ID format
print(f"Flatness ID sample: {flatness_df['ID'].head(5).tolist()}")
print(f"Embeddings material_id sample: {embeddings_df['material_id'].head(5).tolist()}")

# Merge
merged = embeddings_df.merge(
    flatness_df[['ID', 'flatness_score', 'binary_flatness', 'space_group', 'formula']],
    left_on='material_id',
    right_on='ID',
    how='left'
)

print(f"Merged: {len(merged)} rows")
print(f"Merged columns: {list(merged.columns)}")

# Check for missing values
print(f"Missing flatness_score: {merged['flatness_score'].isna().sum()}")
print(f"Missing binary_flatness: {merged['binary_flatness'].isna().sum()}")
print(f"Missing space_group: {merged['space_group'].isna().sum()}")

# Parse z_M from string to numpy array
def parse_zm(z_str):
    """Parse z_M string like '[1.0, 0.0, 0.0, ...]' to list of floats."""
    try:
        return ast.literal_eval(z_str)
    except:
        return [0.0] * 8

merged['z_M_parsed'] = merged['z_M'].apply(parse_zm)

# Check z_M dimensions
z_dims = merged['z_M_parsed'].apply(len)
print(f"z_M dimensions: {z_dims.value_counts().to_dict()}")

# Create binary_flat if not present (threshold at 0.7)
if 'binary_flat' not in merged.columns:
    merged['binary_flat'] = (merged['flatness_score'] >= 0.7).astype(int)
    
print(f"Binary flat distribution: {merged['binary_flat'].value_counts().to_dict()}")

# Select and rename columns for output
output_df = merged[['material_id', 'source_db', 'S_flat', 'flatness_score', 'binary_flat', 
                    'space_group', 'formula', 'z_M_parsed']].copy()
output_df = output_df.rename(columns={'S_flat': 's_flat_original'})

# Save merged data
output_path = repo_root / "data" / "tda_6500" / "merged_6500.csv"
output_df.to_csv(output_path, index=False)
print(f"Saved merged data to {output_path}")

# Also save a version with z_M as list column for easier loading
import json
output_df_json = output_df.copy()
output_df_json['z_M'] = output_df_json['z_M_parsed'].apply(json.dumps)
output_df_json = output_df_json.drop(columns=['z_M_parsed'])
output_df_json.to_csv(repo_root / "data" / "tda_6500" / "merged_6500_with_zm.csv", index=False)
print(f"Saved merged data with JSON z_M to merged_6500_with_zm.csv")

print("\nDone!")