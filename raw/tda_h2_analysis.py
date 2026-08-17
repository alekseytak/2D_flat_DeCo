#!/usr/bin/env python3
"""
Task 2: H₂ persistence curves (voids) analysis.
Characterize H₂ (void) structure across materials, geometry modes, and space groups.
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import warnings
warnings.filterwarnings("ignore")

repo_root = Path(__file__).resolve().parent
out_dir = repo_root / "data" / "tda_6500" / "h2_analysis"
out_dir.mkdir(parents=True, exist_ok=True)

# ============================================================
# Load data
# ============================================================

# 1. Full 6500 montecarlo-256 data
df_6500 = pd.read_csv(repo_root / "data" / "tda_6500" / "tda_6500_pivot.csv")
df_6500 = df_6500.drop_duplicates(subset='material_id', keep='first')
print(f"6500 dataset: {len(df_6500)} materials")

# 2. High N simple 128
simple_128 = pd.read_csv(repo_root / "data" / "tda_244" / "high_npoints_simple_128.csv")
print(f"Simple 128: {len(simple_128)} rows")

# 3. High N montecarlo 128
mc_128 = pd.read_csv(repo_root / "data" / "tda_244" / "high_npoints_montecarlo_128.csv")
print(f"Montecarlo 128: {len(mc_128)} rows")

# Merge with space_group info
tda_244 = pd.read_csv(repo_root / "data" / "tda_244" / "tda_244_pivot.csv")
sg_info = tda_244[['material_id', 'space_group', 'sublattice_element', 'formula', 'flatness_score']].drop_duplicates()

simple_128 = simple_128.merge(sg_info, on='material_id', how='left')
mc_128 = mc_128.merge(sg_info, on='material_id', how='left')

# ============================================================
# H₂ Features Analysis
# ============================================================

# ============================================================
# H₂ Features Analysis
# ============================================================

def get_h2_cols(df):
    """Get H2 column mapping for a dataframe."""
    cols = {}
    # 6500 naming
    if 'H2_count' in df.columns:
        cols['count'] = 'H2_count'
        cols['max_pers'] = 'H2_max_pers'
        cols['mean_pers'] = 'H2_mean_pers'
        cols['sum_pers'] = 'H2_sum_pers'
        cols['longest_birth'] = 'H2_longest_birth'
        cols['longest_death'] = 'H2_longest_death'
        cols['longest_pers'] = 'H2_longest_pers'
    # 244 naming
    elif 'H2_num_intervals' in df.columns:
        cols['count'] = 'H2_num_intervals'
        cols['max_pers'] = 'H2_max_persistence'
        cols['mean_pers'] = 'H2_mean_persistence'
        cols['sum_pers'] = 'H2_sum_persistence'
    return cols


def analyze_h2(df, label):
    """Analyze H2 features in a dataframe."""
    h2_cols = get_h2_cols(df)
    print(f"\n=== {label} ===")
    for key, col in h2_cols.items():
        if col in df.columns:
            vals = pd.to_numeric(df[col], errors='coerce').dropna()
            if len(vals) > 0:
                print(f"  {col}: mean={vals.mean():.6f}, std={vals.std():.6f}, "
                      f"min={vals.min():.6f}, max={vals.max():.6f}, "
                      f"zero%={(vals==0).mean()*100:.1f}%")
    
    # H2 presence
    count_col = h2_cols.get('count')
    if count_col and count_col in df.columns:
        h2_present = (pd.to_numeric(df[count_col], errors='coerce') > 0).sum()
        total = len(df)
        print(f"  H2 present: {h2_present}/{total} ({100*h2_present/total:.1f}%)")
    return df

# Analyze all datasets
analyze_h2(df_6500, "6500 Montecarlo-256")
analyze_h2(simple_128, "Simple-128")
analyze_h2(mc_128, "Montecarlo-128")

# ============================================================
def get_h2_cols(df):
    """Get H2 column mapping for a dataframe."""
    cols = {}
    # 6500 naming
    if 'H2_count' in df.columns:
        cols['count'] = 'H2_count'
        cols['max_pers'] = 'H2_max_pers'
        cols['mean_pers'] = 'H2_mean_pers'
        cols['sum_pers'] = 'H2_sum_pers'
        cols['longest_birth'] = 'H2_longest_birth'
        cols['longest_death'] = 'H2_longest_death'
        cols['longest_pers'] = 'H2_longest_pers'
    # 244 naming
    elif 'H2_num_intervals' in df.columns:
        cols['count'] = 'H2_num_intervals'
        cols['max_pers'] = 'H2_max_persistence'
        cols['mean_pers'] = 'H2_mean_persistence'
        cols['sum_pers'] = 'H2_sum_persistence'
    return cols


def get_h2_count_col(df):
    cols = get_h2_cols(df)
    return cols.get('count')


def get_h2_max_col(df):
    cols = get_h2_cols(df)
    return cols.get('max_pers')

def get_h2_count_col(df):
    """Get the H2 count column name."""
    cols = get_h2_cols(df)
    return cols.get('count')

def get_h2_max_col(df):
    """Get the H2 max persistence column name."""
    cols = get_h2_cols(df)
    return cols.get('max_pers')

# 1. Boxplot H2 count by mode
fig, axes = plt.subplots(1, 3, figsize=(15, 5))
for ax, (df, label) in zip(axes, [(df_6500, "Montecarlo-256"), (simple_128, "Simple-128"), (mc_128, "Montecarlo-128")]):
    count_col = get_h2_count_col(df)
    if count_col:
        h2_count = pd.to_numeric(df[count_col], errors='coerce').dropna()
        if len(h2_count) > 0:
            ax.boxplot(h2_count, vert=True)
            ax.set_title(f"{label} (n={len(h2_count)})")
            ax.set_ylabel("H2 Count")
            ax.grid(True, alpha=0.3)
plt.suptitle("H2 Count Distribution by Geometry Mode")
plt.tight_layout()
plt.savefig(out_dir / "h2_count_by_mode.png", dpi=150)
plt.close()

# 2. H2 max persistence vs flatness
fig, axes = plt.subplots(1, 3, figsize=(15, 5))
for ax, (df, label) in zip(axes, [(df_6500, "Montecarlo-256"), (simple_128, "Simple-128"), (mc_128, "Montecarlo-128")]):
    max_col = get_h2_max_col(df)
    if max_col:
        h2_max = pd.to_numeric(df[max_col], errors='coerce')
        flat = pd.to_numeric(df['flatness_score'], errors='coerce')
        valid = h2_max.notna() & flat.notna()
        if valid.sum() > 10:
            ax.scatter(flat[valid], h2_max[valid], alpha=0.5, s=10)
            ax.set_xlabel('flatness_score')
            ax.set_ylabel('H2_max_pers')
            ax.set_title(f"{label}")
            ax.grid(True, alpha=0.3)
plt.suptitle("H2 Max Persistence vs Flatness Score")
plt.tight_layout()
plt.savefig(out_dir / "h2_max_pers_vs_flatness.png", dpi=150)
plt.close()

# 3. H2 count by space group (top 15)
fig, ax = plt.subplots(figsize=(12, 6))
count_col = get_h2_count_col(df_6500)
if count_col:
    sg_stats = df_6500.groupby('space_group')[count_col].agg(['mean', 'count']).query('count >= 10').sort_values('mean', ascending=False)
    if len(sg_stats) > 0:
        ax.bar(range(len(sg_stats)), sg_stats['mean'].values, color='steelblue', alpha=0.7)
        ax.set_xticks(range(len(sg_stats)))
        ax.set_xticklabels([f"SG {int(x)}" for x in sg_stats.index], rotation=45, ha='right')
        ax.set_ylabel('Mean H2 Count')
        ax.set_title('Mean H2 Count by Space Group (n>=10)')
        ax.grid(True, alpha=0.3, axis='y')
plt.tight_layout()
plt.savefig(out_dir / "h2_count_by_sg.png", dpi=150)
plt.close()

# 4. H2 max persistence distribution
fig, axes = plt.subplots(1, 3, figsize=(15, 5))
for ax, (df, label) in zip(axes, [(df_6500, "Montecarlo-256"), (simple_128, "Simple-128"), (mc_128, "Montecarlo-128")]):
    max_col = get_h2_max_col(df)
    if max_col:
        h2_max = pd.to_numeric(df[max_col], errors='coerce').dropna()
        if len(h2_max) > 0:
            ax.hist(h2_max, bins=30, alpha=0.7, edgecolor='black', density=True)
            ax.set_xlabel('H2 Max Persistence')
            ax.set_ylabel('Density')
            ax.set_title(f"{label} (n={len(h2_max)})")
            ax.grid(True, alpha=0.3)
plt.suptitle("H2 Max Persistence Distribution")
plt.tight_layout()
plt.savefig(out_dir / "h2_max_pers_distribution.png", dpi=150)
plt.close()

# 5. Correlation heatmap
fig, ax = plt.subplots(figsize=(12, 10))
h2_cols = [c for c in df_6500.columns if c.startswith('H2_')]
corr = df_6500[h2_cols + ['flatness_score', 'binary_flat']].corr()
sns.heatmap(corr, annot=True, fmt='.2f', cmap='RdBu_r', center=0, ax=ax, 
            cbar_kws={'shrink': 0.8})
ax.set_title("H2 Features Correlation (Montecarlo-256)")
plt.tight_layout()
plt.savefig(out_dir / "h2_correlation_heatmap.png", dpi=150)
plt.close()

# 6. H2 by geometry mode comparison (244 dataset)
if 'space_group' in simple_128.columns:
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    
    # Simple 128
    count_col = get_h2_count_col(simple_128)
    if count_col:
        simple_sg = simple_128.groupby('space_group')[count_col].agg(['mean', 'count']).query('count >= 5').sort_values('mean', ascending=False).head(15)
        if len(simple_sg) > 0:
            axes[0].bar(range(len(simple_sg)), simple_sg['mean'].values, color='lightcoral', alpha=0.7)
            axes[0].set_xticks(range(len(simple_sg)))
            axes[0].set_xticklabels([f"SG {int(x)}" for x in simple_sg.index], rotation=45, ha='right')
            axes[0].set_title("Simple-128: H2 Count by SG")
            axes[0].grid(True, alpha=0.3, axis='y')
    
    # Montecarlo 128
    count_col = get_h2_count_col(mc_128)
    if count_col:
        mc_sg = mc_128.groupby('space_group')[count_col].agg(['mean', 'count']).query('count >= 5').sort_values('mean', ascending=False).head(15)
        if len(mc_sg) > 0:
            axes[1].bar(range(len(mc_sg)), mc_sg['mean'].values, color='steelblue', alpha=0.7)
            axes[1].set_xticks(range(len(mc_sg)))
            axes[1].set_xticklabels([f"SG {int(x)}" for x in mc_sg.index], rotation=45, ha='right')
            axes[1].set_title("Montecarlo-128: H2 Count by SG")
            axes[1].grid(True, alpha=0.3, axis='y')
    
    plt.tight_layout()
    plt.savefig(out_dir / "h2_count_by_sg_simple_vs_mc.png", dpi=150)
    plt.close()

# 7. H2 count vs H1 max persistence
fig, ax = plt.subplots(figsize=(8, 6))
h1_max = pd.to_numeric(df_6500['H1_max_pers'], errors='coerce')
max_col = get_h2_max_col(df_6500)
if max_col:
    h2_max = pd.to_numeric(df_6500[max_col], errors='coerce')
    valid = h1_max.notna() & h2_max.notna()
    ax.scatter(h1_max[valid], h2_max[valid], alpha=0.3, s=10)
    ax.set_xlabel('H1 Max Persistence')
    ax.set_ylabel('H2 Max Persistence')
    ax.set_title('H1 vs H2 Max Persistence (Montecarlo-256)')
    ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(out_dir / "h1_vs_h2_max_pers.png", dpi=150)
plt.close()
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(out_dir / "h1_vs_h2_max_pers.png", dpi=150)
plt.close()

# 8. H2 presence by binary flat
fig, ax = plt.subplots(figsize=(8, 5))
flat_df = df_6500.dropna(subset=['binary_flat', 'H2_count'])
if len(flat_df) > 0:
    h2_by_flat = flat_df.groupby('binary_flat')['H2_count'].agg(['mean', 'count', 'std'])
    ax.bar([0, 1], [h2_by_flat.loc[0, 'mean'], h2_by_flat.loc[1, 'mean']], 
           yerr=[h2_by_flat.loc[0, 'std'], h2_by_flat.loc[1, 'std']],
           color=['lightcoral', 'lightblue'], alpha=0.7, edgecolor='black',
           tick_label=['Non-flat (0)', 'Flat (1)'])
    ax.set_ylabel('Mean H2 Count')
    ax.set_title('H2 Count by Binary Flat Label')
    ax.grid(True, alpha=0.3, axis='y')
    for i, row in h2_by_flat.iterrows():
        ax.text(i, row['mean'] + row['std'] + 0.1, f"n={int(row['count'])}", ha='center')
plt.tight_layout()
plt.savefig(out_dir / "h2_count_by_binary_flat.png", dpi=150)
plt.close()

# ============================================================
# Summary Statistics Table
# ============================================================

# 1. Boxplot H2 count by mode
fig, axes = plt.subplots(1, 3, figsize=(15, 5))
for ax, (df, label) in zip(axes, [(df_6500, "Montecarlo-256"), (simple_128, "Simple-128"), (mc_128, "Montecarlo-128")]):
    count_col = get_h2_count_col(df)
    if count_col:
        h2_count = pd.to_numeric(df[count_col], errors='coerce').dropna()
        if len(h2_count) > 0:
            ax.boxplot(h2_count, vert=True)
            ax.set_title(f"{label} (n={len(h2_count)})")
            ax.set_ylabel("H2 Count")
            ax.grid(True, alpha=0.3)
plt.suptitle("H2 Count Distribution by Geometry Mode")
plt.tight_layout()
plt.savefig(out_dir / "h2_count_by_mode.png", dpi=150)
plt.close()

# 2. H2 max persistence vs flatness
fig, axes = plt.subplots(1, 3, figsize=(15, 5))
for ax, (df, label) in zip(axes, [(df_6500, "Montecarlo-256"), (simple_128, "Simple-128"), (mc_128, "Montecarlo-128")]):
    max_col = get_h2_max_col(df)
    if max_col:
        h2_max = pd.to_numeric(df[max_col], errors='coerce')
        flat = pd.to_numeric(df['flatness_score'], errors='coerce')
        valid = h2_max.notna() & flat.notna()
        if valid.sum() > 10:
            ax.scatter(flat[valid], h2_max[valid], alpha=0.5, s=10)
            ax.set_xlabel('flatness_score')
            ax.set_ylabel('H2_max_pers')
            ax.set_title(f"{label}")
            ax.grid(True, alpha=0.3)
plt.suptitle("H2 Max Persistence vs Flatness Score")
plt.tight_layout()
plt.savefig(out_dir / "h2_max_pers_vs_flatness.png", dpi=150)
plt.close()

# 3. H2 count by space group (top 15)
fig, ax = plt.subplots(figsize=(12, 6))
count_col = get_h2_count_col(df_6500)
if count_col:
    sg_stats = df_6500.groupby('space_group')[count_col].agg(['mean', 'count']).query('count >= 10').sort_values('mean', ascending=False)
    if len(sg_stats) > 0:
        ax.bar(range(len(sg_stats)), sg_stats['mean'].values, color='steelblue', alpha=0.7)
        ax.set_xticks(range(len(sg_stats)))
        ax.set_xticklabels([f"SG {int(x)}" for x in sg_stats.index], rotation=45, ha='right')
        ax.set_ylabel('Mean H2 Count')
        ax.set_title('Mean H2 Count by Space Group (n>=10)')
        ax.grid(True, alpha=0.3, axis='y')
plt.tight_layout()
plt.savefig(out_dir / "h2_count_by_sg.png", dpi=150)
plt.close()

# 4. H2 max persistence distribution
fig, axes = plt.subplots(1, 3, figsize=(15, 5))
for ax, (df, label) in zip(axes, [(df_6500, "Montecarlo-256"), (simple_128, "Simple-128"), (mc_128, "Montecarlo-128")]):
    max_col = get_h2_max_col(df)
    if max_col:
        h2_max = pd.to_numeric(df[max_col], errors='coerce').dropna()
        if len(h2_max) > 0:
            ax.hist(h2_max, bins=30, alpha=0.7, edgecolor='black', density=True)
            ax.set_xlabel('H2 Max Persistence')
            ax.set_ylabel('Density')
            ax.set_title(f"{label} (n={len(h2_max)})")
            ax.grid(True, alpha=0.3)
plt.suptitle("H2 Max Persistence Distribution")
plt.tight_layout()
plt.savefig(out_dir / "h2_max_pers_distribution.png", dpi=150)
plt.close()

# 5. Correlation heatmap
fig, ax = plt.subplots(figsize=(12, 10))
h2_cols = [c for c in df_6500.columns if c.startswith('H2_')]
corr = df_6500[h2_cols + ['flatness_score', 'binary_flat']].corr()
sns.heatmap(corr, annot=True, fmt='.2f', cmap='RdBu_r', center=0, ax=ax, 
            cbar_kws={'shrink': 0.8})
ax.set_title("H2 Features Correlation (Montecarlo-256)")
plt.tight_layout()
plt.savefig(out_dir / "h2_correlation_heatmap.png", dpi=150)
plt.close()

# 6. H2 by geometry mode comparison (244 dataset)
if 'space_group' in simple_128.columns:
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    
    # Simple 128
    count_col = get_h2_count_col(simple_128)
    if count_col:
        simple_sg = simple_128.groupby('space_group')[count_col].agg(['mean', 'count']).query('count >= 5').sort_values('mean', ascending=False).head(15)
        if len(simple_sg) > 0:
            axes[0].bar(range(len(simple_sg)), simple_sg['mean'].values, color='lightcoral', alpha=0.7)
            axes[0].set_xticks(range(len(simple_sg)))
            axes[0].set_xticklabels([f"SG {int(x)}" for x in simple_sg.index], rotation=45, ha='right')
            axes[0].set_title("Simple-128: H2 Count by SG")
            axes[0].grid(True, alpha=0.3, axis='y')
    
    # Montecarlo 128
    count_col = get_h2_count_col(mc_128)
    if count_col:
        mc_sg = mc_128.groupby('space_group')[count_col].agg(['mean', 'count']).query('count >= 5').sort_values('mean', ascending=False).head(15)
        if len(mc_sg) > 0:
            axes[1].bar(range(len(mc_sg)), mc_sg['mean'].values, color='steelblue', alpha=0.7)
            axes[1].set_xticks(range(len(mc_sg)))
            axes[1].set_xticklabels([f"SG {int(x)}" for x in mc_sg.index], rotation=45, ha='right')
            axes[1].set_title("Montecarlo-128: H2 Count by SG")
            axes[1].grid(True, alpha=0.3, axis='y')
    
    plt.tight_layout()
    plt.savefig(out_dir / "h2_count_by_sg_simple_vs_mc.png", dpi=150)
    plt.close()

# 7. H2 count vs H1 max persistence
fig, ax = plt.subplots(figsize=(8, 6))
h1_max = pd.to_numeric(df_6500['H1_max_pers'], errors='coerce')
max_col = get_h2_max_col(df_6500)
if max_col:
    h2_max = pd.to_numeric(df_6500[max_col], errors='coerce')
    valid = h1_max.notna() & h2_max.notna()
    ax.scatter(h1_max[valid], h2_max[valid], alpha=0.3, s=10)
    ax.set_xlabel('H1 Max Persistence')
    ax.set_ylabel('H2 Max Persistence')
    ax.set_title('H1 vs H2 Max Persistence (Montecarlo-256)')
    ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(out_dir / "h1_vs_h2_max_pers.png", dpi=150)
plt.close()

# 8. H2 presence by binary flat
fig, ax = plt.subplots(figsize=(8, 5))
count_col = get_h2_count_col(df_6500)
if count_col:
    flat_df = df_6500.dropna(subset=['binary_flat', count_col])
    if len(flat_df) > 0:
        h2_by_flat = flat_df.groupby('binary_flat')[count_col].agg(['mean', 'count', 'std'])
        ax.bar([0, 1], [h2_by_flat.loc[0, 'mean'], h2_by_flat.loc[1, 'mean']], 
               yerr=[h2_by_flat.loc[0, 'std'], h2_by_flat.loc[1, 'std']],
               color=['lightcoral', 'lightblue'], alpha=0.7, edgecolor='black',
               tick_label=['Non-flat (0)', 'Flat (1)'])
        ax.set_ylabel('Mean H2 Count')
        ax.set_title('H2 Count by Binary Flat Label')
        ax.grid(True, alpha=0.3, axis='y')
        for i, row in h2_by_flat.iterrows():
            ax.text(i, row['mean'] + row['std'] + 0.1, f"n={int(row['count'])}", ha='center')
plt.tight_layout()
plt.savefig(out_dir / "h2_count_by_binary_flat.png", dpi=150)
plt.close()

# ============================================================
# Summary Statistics Table
# ============================================================

summary_data = []

for df, label in [(df_6500, "montecarlo_256"), (simple_128, "simple_128"), (mc_128, "montecarlo_128")]:
    count_col = get_h2_count_col(df)
    max_col = get_h2_max_col(df)
    mean_col = None
    sum_col = None
    
    cols = get_h2_cols(df)
    mean_col = cols.get('mean_pers')
    sum_col = cols.get('sum_pers')
    
    h2_count = pd.to_numeric(df[count_col], errors='coerce').dropna() if count_col else pd.Series(dtype=float)
    h2_max = pd.to_numeric(df[max_col], errors='coerce').dropna() if max_col else pd.Series(dtype=float)
    h2_mean = pd.to_numeric(df[mean_col], errors='coerce').dropna() if mean_col else pd.Series(dtype=float)
    h2_sum = pd.to_numeric(df[sum_col], errors='coerce').dropna() if sum_col else pd.Series(dtype=float)
    
    summary_data.append({
        'mode': label,
        'n_materials': len(df),
        'H2_present_pct': (h2_count > 0).mean() * 100 if len(h2_count) > 0 else 0,
        'H2_count_mean': h2_count.mean() if len(h2_count) > 0 else 0,
        'H2_count_max': h2_count.max() if len(h2_count) > 0 else 0,
        'H2_max_pers_mean': h2_max.mean() if len(h2_max) > 0 else 0,
        'H2_max_pers_max': h2_max.max() if len(h2_max) > 0 else 0,
        'H2_mean_pers_mean': h2_mean.mean() if len(h2_mean) > 0 else 0,
        'H2_sum_pers_mean': h2_sum.mean() if len(h2_sum) > 0 else 0,
    })

summary_df = pd.DataFrame(summary_data)
summary_df.to_csv(out_dir / "h2_summary_statistics.csv", index=False)
print("\n=== H2 Summary Statistics ===")
print(summary_df.to_string(index=False))

# By space group and binary flat
count_col = get_h2_count_col(df_6500)
if count_col:
    sg_summary = df_6500.groupby('space_group')[count_col].agg(['mean', 'std', 'count', lambda x: (x>0).mean()*100]).rename(columns={'<lambda_0>': 'present_pct'})
    sg_summary = sg_summary.query('count >= 10').sort_values('mean', ascending=False)
    sg_summary.to_csv(out_dir / "h2_by_space_group.csv")

    flat_summary = df_6500.groupby('binary_flat')[count_col].agg(['mean', 'std', 'count', lambda x: (x>0).mean()*100]).rename(columns={'<lambda_0>': 'present_pct'})
    flat_summary.to_csv(out_dir / "h2_by_binary_flat.csv")

    print("\n=== H2 by Binary Flat ===")
    print(flat_summary.to_string())

print(f"\nAll outputs saved to {out_dir}")
print("Done!")