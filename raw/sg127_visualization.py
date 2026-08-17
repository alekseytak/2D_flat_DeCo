#!/usr/bin/env python3
"""
Comprehensive SG 127 analysis and visualization
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from scipy import stats
import warnings
warnings.filterwarnings("ignore")

repo_root = Path(__file__).resolve().parent
out_dir = repo_root / "data" / "tda_244" / "plots"
out_dir.mkdir(parents=True, exist_ok=True)

# Load data
pivot = pd.read_csv(repo_root / "data" / "tda_244" / "tda_244_pivot.csv")
local_tda = pd.read_csv(repo_root / "data" / "tda_244" / "tsne_local_tda.csv")

# Merge local TDA
df = pivot.merge(local_tda, on='material_id', how='left')

# Focus SGs
focus_sgs = [127, 2, 14, 1, 12, 11, 162]
focus_df = df[df['space_group'].isin(focus_sgs)].copy()

# TDA columns
tda_cols = [
    'simple_H1_max_persistence', 'simple_H1_num_intervals', 'simple_H1_sum_persistence',
    'montecarlo_H1_max_persistence', 'montecarlo_H1_num_intervals', 'montecarlo_H1_sum_persistence',
    'ulam_H1_max_persistence', 'ulam_H1_num_intervals', 'ulam_H1_sum_persistence',
]

local_cols = [c for c in df.columns if c.startswith('local_H') and ('max_pers' in c or 'num' in c)]

# ============================================================
# PLOT 1: Boxplots by SG for key TDA features
# ============================================================
fig, axes = plt.subplots(3, 3, figsize=(16, 12))
axes = axes.flatten()

for ax, col in zip(axes, tda_cols):
    data = [focus_df[focus_df['space_group']==sg][col].dropna().values for sg in focus_sgs]
    bp = ax.boxplot(data, tick_labels=[f'SG {sg}' for sg in focus_sgs], patch_artist=True)
    for i, patch in enumerate(bp['boxes']):
        patch.set_facecolor('salmon' if focus_sgs[i] == 127 else 'lightblue')
    ax.set_title(col.replace('_', ' '), fontsize=10)
    ax.set_ylabel('Value')
    ax.grid(True, alpha=0.3)
    ax.tick_params(axis='x', rotation=45)

plt.suptitle('TDA H1 Features by Space Group (SG 127 highlighted)', fontsize=14)
plt.tight_layout()
plt.savefig(out_dir / 'sg127_boxplots_tda.png', dpi=150)
plt.close()
print("Saved: sg127_boxplots_tda.png")

# ============================================================
# PLOT 2: H1 max_pers vs flatness, colored by SG
# ============================================================
fig, axes = plt.subplots(1, 3, figsize=(18, 5))
for ax, mode, col in zip(axes, ['simple', 'montecarlo', 'ulam'], 
                         ['simple_H1_max_persistence', 'montecarlo_H1_max_persistence', 'ulam_H1_max_persistence']):
    for sg in focus_sgs:
        sg_data = focus_df[focus_df['space_group']==sg]
        color = 'red' if sg == 127 else None
        alpha = 0.8 if sg == 127 else 0.4
        s = 50 if sg == 127 else 20
        ax.scatter(sg_data['flatness_score'], sg_data[col], 
                   label=f'SG {sg}', alpha=alpha, s=s, c=color)
    ax.set_xlabel('flatness_score')
    ax.set_ylabel(f'{mode} H1 max_persistence')
    ax.set_title(f'{mode.capitalize()} H1 max_pers vs Flatness')
    ax.legend(fontsize=8)
    ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig(out_dir / 'sg127_scatter_h1_vs_flatness.png', dpi=150)
plt.close()
print("Saved: sg127_scatter_h1_vs_flatness.png")

# ============================================================
# PLOT 3: Local TDA features by SG
# ============================================================
local_key_cols = ['local_H0_num', 'local_H0_max_pers', 'local_H1_num', 'local_H1_max_pers', 'local_H2_num', 'local_H2_max_pers']
fig, axes = plt.subplots(2, 3, figsize=(16, 10))
axes = axes.flatten()

for ax, col in zip(axes, local_key_cols):
    data = [focus_df[focus_df['space_group']==sg][col].dropna().values for sg in focus_sgs]
    bp = ax.boxplot(data, tick_labels=[f'SG {sg}' for sg in focus_sgs], patch_artist=True)
    for i, patch in enumerate(bp['boxes']):
        patch.set_facecolor('salmon' if focus_sgs[i] == 127 else 'lightblue')
    ax.set_title(col.replace('_', ' '), fontsize=10)
    ax.set_ylabel('Value')
    ax.grid(True, alpha=0.3)
    ax.tick_params(axis='x', rotation=45)

plt.suptitle('Local TDA Features (30-NN on t-SNE) by Space Group', fontsize=14)
plt.tight_layout()
plt.savefig(out_dir / 'sg127_boxplots_local_tda.png', dpi=150)
plt.close()
print("Saved: sg127_boxplots_local_tda.png")

# ============================================================
# PLOT 4: Statistical significance heatmap
# ============================================================
all_cols = tda_cols + local_key_cols
sg127_data = focus_df[focus_df['space_group']==127]
other_data = focus_df[focus_df['space_group'].isin([2, 14, 1])]

stats_results = []
for col in all_cols:
    v127 = pd.to_numeric(sg127_data[col], errors='coerce').dropna()
    voth = pd.to_numeric(other_data[col], errors='coerce').dropna()
    if len(v127) > 3 and len(voth) > 3:
        stat, p = stats.mannwhitneyu(v127, voth, alternative='two-sided')
        diff = v127.mean() - voth.mean()
        stats_results.append({
            'feature': col,
            'SG127_mean': v127.mean(),
            'Others_mean': voth.mean(),
            'diff': diff,
            'p_value': p,
            'significant': p < 0.05
        })

stats_df = pd.DataFrame(stats_results).sort_values('p_value')
print("\n=== STATISTICAL TESTS (SG 127 vs SG 2,14,1) ===")
for _, row in stats_df.iterrows():
    sig = '***' if row['p_value'] < 0.001 else '**' if row['p_value'] < 0.01 else '*' if row['p_value'] < 0.05 else ''
    print(f"  {row['feature']:35s}: diff={row['diff']:+.4f}, p={row['p_value']:.4f} {sig}")

# Heatmap
heatmap_data = stats_df.set_index('feature')[['diff', 'p_value']].copy()
heatmap_data['-log10(p)'] = -np.log10(heatmap_data['p_value'].clip(lower=1e-10))

fig, ax = plt.subplots(figsize=(10, 8))
# Normalize diff for color
diff_norm = (heatmap_data['diff'] - heatmap_data['diff'].mean()) / heatmap_data['diff'].std()
im = ax.imshow(diff_norm.values.reshape(-1, 1), aspect='auto', cmap='RdBu_r', vmin=-2, vmax=2)
ax.set_yticks(range(len(heatmap_data)))
ax.set_yticklabels(heatmap_data.index, fontsize=9)
ax.set_xticks([0])
ax.set_xticklabels(['Mean Diff (SG127 - Others)'], fontsize=10)
plt.colorbar(im, ax=ax, label='Normalized Mean Difference')
# Annotate p-values
for i, (_, row) in enumerate(heatmap_data.iterrows()):
    p = row['p_value']
    sig = '***' if p < 0.001 else '**' if p < 0.01 else '*' if p < 0.05 else ''
    ax.text(0, i, f'{row["diff"]:+.3f} {sig}', ha='center', va='center', fontsize=9)
ax.set_title('SG 127 vs Others: Mean Difference & Significance', fontsize=12)
plt.tight_layout()
plt.savefig(out_dir / 'sg127_significance_heatmap.png', dpi=150)
plt.close()
print("Saved: sg127_significance_heatmap.png")

# ============================================================
# PLOT 6: SG 127 materials detail
# ============================================================
sg127_detail = pivot[pivot['space_group']==127][['material_id', 'formula', 'sublattice_element', 
                                                   'flatness_score', 'simple_H1_max_persistence',
                                                   'montecarlo_H1_max_persistence', 'ulam_H1_max_persistence']].copy()

fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# Flatness distribution
ax = axes[0, 0]
sg127_detail['flatness_score'].hist(bins=10, ax=ax, color='salmon', edgecolor='black', alpha=0.7)
ax.set_xlabel('flatness_score')
ax.set_ylabel('Count')
ax.set_title('SG 127: Flatness Score Distribution')
ax.grid(True, alpha=0.3)

# Sublattice element
ax = axes[0, 1]
sub_counts = sg127_detail['sublattice_element'].value_counts()
ax.bar(range(len(sub_counts)), sub_counts.values, color='lightblue', edgecolor='black')
ax.set_xticks(range(len(sub_counts)))
ax.set_xticklabels(sub_counts.index, rotation=45, ha='right')
ax.set_ylabel('Count')
ax.set_title('SG 127: Sublattice Elements')
ax.grid(True, alpha=0.3, axis='y')

# H1 max_pers by mode
ax = axes[1, 0]
modes = ['simple', 'montecarlo', 'ulam']
for mode in modes:
    col = f'{mode}_H1_max_persistence'
    ax.hist(sg127_detail[col].dropna(), bins=10, alpha=0.5, label=mode)
ax.set_xlabel('H1 max_persistence')
ax.set_ylabel('Count')
ax.set_title('SG 127: H1 max_persistence by Geometry Mode')
ax.legend()
ax.grid(True, alpha=0.3)

# Flatness vs H1 max_pers (scatter)
ax = axes[1, 1]
for mode in modes:
    col = f'{mode}_H1_max_persistence'
    ax.scatter(sg127_detail['flatness_score'], sg127_detail[col], label=mode, alpha=0.7, s=50)
ax.set_xlabel('flatness_score')
ax.set_ylabel('H1 max_persistence')
ax.set_title('SG 127: Flatness vs H1 max_persistence')
ax.legend()
ax.grid(True, alpha=0.3)

plt.suptitle('SG 127 (P4/mmm, Tetragonal) Detailed Analysis', fontsize=14)
plt.tight_layout()
plt.savefig(out_dir / 'sg127_detail.png', dpi=150)
plt.close()
print("Saved: sg127_detail.png")

print(f"\nAll plots saved to {out_dir}")