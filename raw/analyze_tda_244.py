import pandas as pd
import numpy as np

# Load results
df = pd.read_csv("/Users/kovganovaekaterirna/2D_flat_DeCo/data/tda_244/tda_244_results.csv")
print(f"Loaded {len(df)} rows, {len(df.columns)} columns")
print(f"Unique materials: {df['material_id'].nunique()}")
print(f"Unique modes per material: {df.groupby('material_id')['geometry_mode'].nunique().unique()}")

# Check modes present
print(f"\nModes: {df['geometry_mode'].unique()}")

# For each mode, get the subset
modes = ["simple", "montecarlo", "ulam"]

for mode in modes:
    mode_df = df[df["geometry_mode"] == mode]
    print(f"\n=== {mode.upper()} ({len(mode_df)} materials) ===")
    
    # Key H1 columns
    cols = {
        "H1_num_intervals": f"{mode}_H1_num_intervals",
        "H1_num_finite": f"{mode}_H1_num_finite",
        "H1_max_persistence": f"{mode}_H1_max_persistence",
        "H1_mean_persistence": f"{mode}_H1_mean_persistence",
        "H1_sum_persistence": f"{mode}_H1_sum_persistence",
        "H1_longest_persistence": f"{mode}_H1_longest_persistence",
    }
    
    available = {k: v for k, v in cols.items() if v in mode_df.columns}
    for k, v in available.items():
        vals = pd.to_numeric(mode_df[v], errors='coerce').dropna()
        if len(vals) > 0:
            print(f"  {k}: mean={vals.mean():.6f}, std={vals.std():.6f}, "
                  f"min={vals.min():.6f}, max={vals.max():.6f}, median={vals.median():.6f}")
    
    # Correlation with flatness_score
    print(f"\n  Correlations with flatness_score:")
    flatness = pd.to_numeric(mode_df["flatness_score"], errors='coerce')
    for k, v in available.items():
        feat = pd.to_numeric(mode_df[v], errors='coerce')
        valid = flatness.notna() & feat.notna()
        if valid.sum() > 10:
            corr = flatness[valid].corr(feat[valid])
            print(f"    {k}: r = {corr:.4f} (n={valid.sum()})")

# Top materials by Ulam H1_max_persistence
print("\n=== TOP 10 MATERIALS BY ULAM H1_MAX_PERSISTENCE ===")
if "ulam_H1_max_persistence" in df.columns:
    top = df[df["geometry_mode"] == "ulam"].copy()
    top["ulam_H1_max_persistence"] = pd.to_numeric(top["ulam_H1_max_persistence"], errors='coerce')
    top = top.nlargest(10, "ulam_H1_max_persistence")
    for _, row in top.iterrows():
        print(f"  {row['material_id']}: formula={row['formula']}, space_group={row['space_group']}, "
              f"flatness={row['flatness_score']:.4f}, sublattice={row['sublattice_element']}, "
              f"H1_max_pers={row['ulam_H1_max_persistence']:.6f}")

# Bottom materials by Ulam H1_max_persistence
print("\n=== BOTTOM 10 MATERIALS BY ULAM H1_MAX_PERSISTENCE ===")
if "ulam_H1_max_persistence" in df.columns:
    bot = df[df["geometry_mode"] == "ulam"].copy()
    bot["ulam_H1_max_persistence"] = pd.to_numeric(bot["ulam_H1_max_persistence"], errors='coerce')
    bot = bot.nsmallest(10, "ulam_H1_max_persistence")
    for _, row in bot.iterrows():
        print(f"  {row['material_id']}: formula={row['formula']}, space_group={row['space_group']}, "
              f"flatness={row['flatness_score']:.4f}, sublattice={row['sublattice_element']}, "
              f"H1_max_pers={row['ulam_H1_max_persistence']:.6f}")

# Compare simple vs montecarlo vs ulam for same materials
print("\n=== PER-MATERIAL COMPARISON (H1_max_persistence) ===")
pivot = df.pivot_table(
    index="material_id", 
    columns="geometry_mode", 
    values=["H1_max_persistence", "H1_num_intervals", "H1_sum_persistence"],
    aggfunc="first"
)
# Flatten column names
pivot.columns = [f"{col[1]}_{col[0]}" for col in pivot.columns]
pivot = pivot.reset_index()

# Merge with flatness info
flat_info = df[["material_id", "flatness_score", "formula", "space_group", "sublattice_element"]].drop_duplicates()
pivot = pivot.merge(flat_info, on="material_id")

print(f"Materials with all 3 modes: {len(pivot.dropna(subset=['simple_H1_max_persistence', 'montecarlo_H1_max_persistence', 'ulam_H1_max_persistence']))}")

# Correlation between modes
valid = pivot.dropna(subset=['simple_H1_max_persistence', 'montecarlo_H1_max_persistence', 'ulam_H1_max_persistence'])
print(f"\nCorrelations between modes (H1_max_persistence):")
print(f"  simple vs montecarlo: {valid['simple_H1_max_persistence'].corr(valid['montecarlo_H1_max_persistence']):.4f}")
print(f"  simple vs ulam: {valid['simple_H1_max_persistence'].corr(valid['ulam_H1_max_persistence']):.4f}")
print(f"  montecarlo vs ulam: {valid['montecarlo_H1_max_persistence'].corr(valid['ulam_H1_max_persistence']):.4f}")

# Ulam H1 num intervals distribution
print("\n=== ULAM H1_NUM_INTERVALS DISTRIBUTION ===")
if 'ulam_H1_num_intervals' in pivot.columns:
    vals = pd.to_numeric(pivot['ulam_H1_num_intervals'], errors='coerce').dropna()
    print(f"  Mean: {vals.mean():.1f}, Std: {vals.std():.1f}")
    print(f"  Min: {vals.min()}, Max: {vals.max()}")
    print(f"  Median: {vals.median():.1f}")
    print(f"  >20: {(vals > 20).sum()}, >30: {(vals > 30).sum()}, >40: {(vals > 40).sum()}")

# Save pivot for further analysis
pivot.to_csv("/Users/kovganovaekaterirna/2D_flat_DeCo/data/tda_244/tda_244_pivot.csv", index=False)
print("\nSaved pivot table to data/tda_244/tda_244_pivot.csv")