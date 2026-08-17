#!/usr/bin/env python3
"""
Task 4: Space Group 127 deep dive
Analyze why SG 127 shows anomalously high H1 persistence
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import json
import warnings
warnings.filterwarnings("ignore")

repo_root = Path(__file__).resolve().parent
out_dir = repo_root / "data" / "tda_6500" / "sg127_analysis"
out_dir.mkdir(parents=True, exist_ok=True)

# Load data
df_6500 = pd.read_csv(repo_root / "data" / "tda_6500" / "tda_6500_pivot.csv")
df_6500 = df_6500.drop_duplicates(subset='material_id', keep='first')

# Load complete sublattice mapping
sublattice_map = pd.read_csv(repo_root / "material_sublattice_map_complete.csv")
sublattice_dict = dict(zip(sublattice_map['material_id'], sublattice_map['sublattice_element']))

# Add sublattice_element to df_6500
df_6500['sublattice_element'] = df_6500['material_id'].map(sublattice_dict)

# Filter SG 127
sg127 = df_6500[df_6500['space_group'] == 127].copy()
print(f"SG 127 materials: {len(sg127)}")

# Load fingerprints for SG 127
fp_path = repo_root / "5.Sublattice_extraction_and_vectorization" / "244_fingerprint_reduced_lattice_DOS_only_flatmaterials.json"
with open(fp_path, 'r') as f:
    fps = json.load(f)

sg127_ids = sg127['material_id'].tolist()
sg127_fps = {}
for mid in sg127_ids:
    if mid in fps:
        sg127_fps[mid] = fps[mid]

print(f"SG 127 fingerprints found: {len(sg127_fps)}")

# ============================================================
# 1. Material Details
# ============================================================
print("\n=== SG 127 Materials ===")
for _, row in sg127.iterrows():
    print(f"  {row['material_id']}: {row['formula']} (sub={row['sublattice_element']}) flatness={row['flatness_score']:.4f}")

# Sublattice distribution
print("\nSublattice elements:")
print(sg127['sublattice_element'].value_counts())

# ============================================================
# 2. TDA Feature Comparison
# ============================================================
print("\n=== TDA Features: SG 127 vs All ===")
tda_cols = [c for c in df_6500.columns if c.startswith(('H1_', 'H2_'))]

for col in tda_cols:
    sg127_vals = pd.to_numeric(sg127[col], errors='coerce').dropna()
    all_vals = pd.to_numeric(df_6500[col], errors='coerce').dropna()
    if len(sg127_vals) > 0 and len(all_vals) > 0:
        ratio = sg127_vals.mean() / all_vals.mean() if all_vals.mean() != 0 else np.inf
        print(f"  {col:30s}: SG127={sg127_vals.mean():.6f}, All={all_vals.mean():.6f}, Ratio={ratio:.2f}x")

# ============================================================
# 3. Fingerprint Analysis
# ============================================================
print("\n=== Fingerprint Analysis ===")

def fp_to_vector(fp_list, target_dim=64):
    arr = np.array(fp_list, dtype=float)
    if len(arr) <= target_dim:
        return arr
    stride = len(arr) // target_dim
    indices = np.arange(0, len(arr), stride)[:target_dim]
    return arr[indices]

sg127_vectors = []
all_vectors = []

for mid, data in fps.items():
    vec = fp_to_vector(data['structure_fingerprint'], target_dim=64)
    if mid in sg127_ids:
        sg127_vectors.append(vec)
    all_vectors.append(vec)

sg127_arr = np.array(sg127_vectors)
all_arr = np.array(all_vectors)

print(f"SG 127 mean fingerprint (first 10 dims): {sg127_arr.mean(axis=0)[:10]}")
print(f"All mean fingerprint (first 10 dims): {all_arr.mean(axis=0)[:10]}")

# Top differing dimensions
diff = sg127_arr.mean(axis=0) - all_arr.mean(axis=0)
top_diff_idx = np.argsort(np.abs(diff))[-15:][::-1]
print("\nTop fingerprint dimensions where SG 127 differs:")
for idx in top_diff_idx:
    print(f"  dim {idx:3d}: SG127={sg127_arr.mean(axis=0)[idx]:.6f}, All={all_arr.mean(axis=0)[idx]:.6f}, diff={diff[idx]:+.6f}")

# ============================================================
# 4. SG 127 vs Other Key Space Groups
# ============================================================
print("\n=== SG 127 vs Other Key SGs ===")
key_sgs = [127, 2, 14, 1, 12, 11, 164, 129]
for sg in key_sgs:
    sg_df = df_6500[df_6500['space_group'] == sg]
    if len(sg_df) < 5:
        continue
    h1_max = pd.to_numeric(sg_df['H1_max_pers'], errors='coerce').dropna()
    h1_count = pd.to_numeric(sg_df['H1_count'], errors='coerce').dropna()
    h2_max = pd.to_numeric(sg_df['H2_max_pers'], errors='coerce').dropna()
    print(f"  SG {sg:3d} (n={len(sg_df):3d}): H1_max={h1_max.mean():.6f}, H1_count={h1_count.mean():.1f}, H2_max={h2_max.mean():.6f}")

# ============================================================
# 5. Visualizations
# ============================================================
fig, axes = plt.subplots(2, 3, figsize=(15, 10))

# 1. H1 max_pers distribution
ax = axes[0, 0]
h1_max_all = pd.to_numeric(df_6500['H1_max_pers'], errors='coerce').dropna()
h1_max_127 = pd.to_numeric(sg127['H1_max_pers'], errors='coerce').dropna()
ax.hist(h1_max_all, bins=30, alpha=0.5, label='All', density=True)
ax.hist(h1_max_127, bins=15, alpha=0.7, label='SG 127', density=True, color='red')
ax.set_xlabel('H1 max_pers')
ax.set_ylabel('Density')
ax.set_title('H1 max_pers Distribution')
ax.legend()
ax.grid(True, alpha=0.3)

# 2. H1 count distribution
ax = axes[0, 1]
h1_count_all = pd.to_numeric(df_6500['H1_count'], errors='coerce').dropna()
h1_count_127 = pd.to_numeric(sg127['H1_count'], errors='coerce').dropna()
ax.hist(h1_count_all, bins=30, alpha=0.5, label='All', density=True)
ax.hist(h1_count_127, bins=10, alpha=0.7, label='SG 127', density=True, color='red')
ax.set_xlabel('H1 count')
ax.set_ylabel('Density')
ax.set_title('H1 Count Distribution')
ax.legend()
ax.grid(True, alpha=0.3)

# 3. H2 max_pers distribution
ax = axes[0, 2]
h2_max_all = pd.to_numeric(df_6500['H2_max_pers'], errors='coerce').dropna()
h2_max_127 = pd.to_numeric(sg127['H2_max_pers'], errors='coerce').dropna()
ax.hist(h2_max_all, bins=30, alpha=0.5, label='All', density=True)
ax.hist(h2_max_127, bins=10, alpha=0.7, label='SG 127', density=True, color='red')
ax.set_xlabel('H2 max_pers')
ax.set_ylabel('Density')
ax.set_title('H2 max_pers Distribution')
ax.legend()
ax.grid(True, alpha=0.3)

# 4. Flatness vs H1 max_pers
ax = axes[1, 0]
flat_all = pd.to_numeric(df_6500['flatness_score'], errors='coerce')
h1_max_all = pd.to_numeric(df_6500['H1_max_pers'], errors='coerce')
valid = flat_all.notna() & h1_max_all.notna()
ax.scatter(flat_all[valid], h1_max_all[valid], alpha=0.3, s=5, label='All')
ax.scatter(sg127['flatness_score'], pd.to_numeric(sg127['H1_max_pers'], errors='coerce'), 
           alpha=0.8, s=50, label='SG 127', color='red')
ax.set_xlabel('flatness_score')
ax.set_ylabel('H1 max_pers')
ax.set_title('Flatness vs H1 max_pers')
ax.legend()
ax.grid(True, alpha=0.3)

# 5. Boxplot by key SGs
ax = axes[1, 1]
key_sgs = [127, 2, 14, 1, 12, 11, 164, 129]
sg_data = []
sg_labels = []
for sg in key_sgs:
    sg_df = df_6500[df_6500['space_group'] == sg]
    if len(sg_df) >= 10:
        vals = pd.to_numeric(sg_df['H1_max_pers'], errors='coerce').dropna()
        if len(vals) > 0:
            sg_data.append(vals)
            sg_labels.append(f'SG {sg}')
if sg_data:
    bp = ax.boxplot(sg_data, tick_labels=sg_labels, patch_artist=True)
    for patch, label in zip(bp['boxes'], sg_labels):
        patch.set_facecolor('red' if '127' in label else 'lightblue')
ax.set_ylabel('H1 max_pers')
ax.set_title('H1 max_pers by Space Group')
ax.grid(True, alpha=0.3)
plt.setp(ax.get_xticklabels(), rotation=45, ha='right')

# 6. Fingerprint heatmap (top diff dims)
ax = axes[1, 2]
top_dims = top_diff_idx[:10]
heatmap_data = np.vstack([sg127_arr.mean(axis=0)[top_dims], all_arr.mean(axis=0)[top_dims]])
im = ax.imshow(heatmap_data, aspect='auto', cmap='RdBu_r', vmin=-0.1, vmax=0.1)
ax.set_yticks([0, 1])
ax.set_yticklabels(['SG 127 mean', 'All mean'])
ax.set_xticks(range(len(top_dims)))
ax.set_xticklabels([f'dim {d}' for d in top_dims], rotation=45, ha='right')
ax.set_title('Fingerprint: Top 10 Diff Dims')
plt.colorbar(im, ax=ax, label='Mean value')

plt.suptitle('Space Group 127 Deep Dive Analysis', fontsize=14)
plt.tight_layout()
plt.savefig(out_dir / 'sg127_analysis.png', dpi=150)
plt.close()

print(f"\nPlots saved to {out_dir}/sg127_analysis.png")

# ============================================================
# 6. Save Summary
# ============================================================
summary = {
    'sg127_count': len(sg127),
    'sg127_materials': sg127[['material_id', 'formula', 'sublattice_element', 'flatness_score']].to_dict('records'),
    'tda_comparison': {},
    'fingerprint_top_diff': {f'dim_{int(idx)}': {'sg127': float(sg127_arr.mean(axis=0)[idx]), 
                                                     'all': float(all_arr.mean(axis=0)[idx]),
                                                     'diff': float(diff[idx])} for idx in top_diff_idx},
    'sg_comparison': {}
}

for col in tda_cols:
    sg127_vals = pd.to_numeric(sg127[col], errors='coerce').dropna()
    all_vals = pd.to_numeric(df_6500[col], errors='coerce').dropna()
    if len(sg127_vals) > 0 and len(all_vals) > 0:
        summary['tda_comparison'][col] = {
            'sg127_mean': float(sg127_vals.mean()),
            'all_mean': float(all_vals.mean()),
            'ratio': float(sg127_vals.mean() / all_vals.mean()) if all_vals.mean() != 0 else None
        }

for sg in key_sgs:
    sg_df = df_6500[df_6500['space_group'] == sg]
    if len(sg_df) >= 5:
        h1_max = pd.to_numeric(sg_df['H1_max_pers'], errors='coerce').dropna()
        h1_count = pd.to_numeric(sg_df['H1_count'], errors='coerce').dropna()
        h2_max = pd.to_numeric(sg_df['H2_max_pers'], errors='coerce').dropna()
        summary['sg_comparison'][f'sg_{sg}'] = {
            'n': int(len(sg_df)),
            'h1_max_mean': float(h1_max.mean()) if len(h1_max) > 0 else 0,
            'h1_count_mean': float(h1_count.mean()) if len(h1_count) > 0 else 0,
            'h2_max_mean': float(h2_max.mean()) if len(h2_max) > 0 else 0,
        }

with open(out_dir / 'sg127_summary.json', 'w') as f:
    json.dump(summary, f, indent=2)

print(f"\nSummary saved to {out_dir}/sg127_summary.json")
print("\nDone!")