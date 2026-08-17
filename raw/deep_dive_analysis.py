#!/usr/bin/env python3
"""
Deep dive analysis:
1. Track 1: Space Group 127 + others detailed analysis
2. Track 2: Local TDA features for classification
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.model_selection import cross_val_score, StratifiedKFold
import warnings
warnings.filterwarnings("ignore")

repo_root = Path(__file__).resolve().parent

# Load data
pivot = pd.read_csv(repo_root / "data" / "tda_244" / "tda_244_pivot.csv")
local_tda = pd.read_csv(repo_root / "data" / "tda_244" / "tsne_local_tda.csv")

# Merge local TDA with pivot
df = pivot.merge(local_tda, on='material_id', how='left')
print(f"Merged data: {len(df)} materials")

# ============================================================
# TRACK 1: Deep dive on Space Groups
# ============================================================
print("\n" + "="*60)
print("TRACK 1: SPACE GROUP DEEP DIVE (SG 2, 14, 127, etc.)")
print("="*60)

# Top SGs by count
sg_counts = df['space_group'].value_counts()
top_sgs = sg_counts.head(10).index.tolist()
print(f"Top 10 SGs: {top_sgs}")

# Focus on SG 127 (anomalous H1) + top 3
focus_sgs = [127, 2, 14, 1]
focus_df = df[df['space_group'].isin(focus_sgs)].copy()

print(f"\nFocus SGs sample sizes:")
for sg in focus_sgs:
    cnt = len(focus_df[focus_df['space_group']==sg])
    print(f"  SG {sg}: {cnt} materials")

# Boxplot data preparation
tda_cols = [
    'simple_H1_max_persistence', 'simple_H1_num_intervals', 'simple_H1_sum_persistence',
    'montecarlo_H1_max_persistence', 'montecarlo_H1_num_intervals', 'montecarlo_H1_sum_persistence',
    'ulam_H1_max_persistence', 'ulam_H1_num_intervals', 'ulam_H1_sum_persistence',
]

# Check which local TDA columns exist
local_cols = [c for c in df.columns if c.startswith('local_H')]
print(f"\nLocal TDA columns: {local_cols}")

# ============================================================
# PLOTS
# ============================================================

out_dir = repo_root / "data" / "tda_244" / "plots"
out_dir.mkdir(parents=True, exist_ok=True)

# 1. Boxplots: H1 max persistence by SG
fig, axes = plt.subplots(3, 3, figsize=(15, 12))
axes = axes.flatten()

for idx, col in enumerate(tda_cols):
    ax = axes[idx]
    data = [focus_df[focus_df['space_group']==sg][col].dropna().values for sg in focus_sgs]
    bp = ax.boxplot(data, tick_labels=[f'SG {sg}' for sg in focus_sgs], patch_artist=True)
    for patch in bp['boxes']:
        patch.set_facecolor('lightblue')
    ax.set_title(col.replace('_', ' '))
    ax.set_ylabel('Value')
    ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig(out_dir / "boxplot_h1_by_sg.png", dpi=150)
plt.close()
print(f"Saved boxplot to {out_dir}/boxplot_h1_by_sg.png")

# 2. Scatter: H1 max_pers vs flatness_score, colored by SG
fig, axes = plt.subplots(1, 3, figsize=(18, 5))
for idx, mode in enumerate(['simple', 'montecarlo', 'ulam']):
    ax = axes[idx]
    col = f'{mode}_H1_max_persistence'
    for sg in focus_sgs:
        sg_data = focus_df[focus_df['space_group']==sg]
        ax.scatter(sg_data['flatness_score'], sg_data[col], 
                   label=f'SG {sg}', alpha=0.6, s=30)
    ax.set_xlabel('flatness_score')
    ax.set_ylabel(f'{mode} H1 max_persistence')
    ax.set_title(f'{mode.capitalize()} H1 max_pers vs Flatness')
    ax.legend()
    ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig(out_dir / "scatter_h1_vs_flatness_by_sg.png", dpi=150)
plt.close()
print(f"Saved scatter to {out_dir}/scatter_h1_vs_flatness_by_sg.png")

# 3. Statistical comparison: SG 127 vs others
print("\n--- SG 127 vs Others (Mann-Whitney U) ---")
from scipy import stats

sg127 = focus_df[focus_df['space_group']==127]
others = focus_df[focus_df['space_group'].isin([2, 14, 1])]

for col in tda_cols:
    v127 = pd.to_numeric(sg127[col], errors='coerce').dropna()
    voth = pd.to_numeric(others[col], errors='coerce').dropna()
    if len(v127) > 5 and len(voth) > 5:
        stat, p = stats.mannwhitneyu(v127, voth, alternative='two-sided')
        diff = v127.mean() - voth.mean()
        sig = '***' if p<0.001 else '**' if p<0.01 else '*' if p<0.05 else ''
        print(f"  {col:35s}: SG127={v127.mean():.4f}, Others={voth.mean():.4f}, diff={diff:+.4f}, p={p:.4f} {sig}")

# 4. Distribution of H2 presence by SG (from high_npoints)
print("\n--- H2 presence by SG (from high_npoints_128) ---")
try:
    mc128 = pd.read_csv(repo_root / "data" / "tda_244" / "high_npoints_montecarlo_128.csv")
    # Merge with space_group info
    mc128 = mc128.merge(df[['material_id', 'space_group']].drop_duplicates(), on='material_id', how='left')
    
    for sg in focus_sgs:
        sg_data = mc128[mc128['space_group']==sg]
        h2_present = (sg_data['H2_num_intervals'] > 0).sum()
        total = len(sg_data)
        print(f"  SG {sg}: H2 present in {h2_present}/{total} ({100*h2_present/total:.1f}%)")
        if h2_present > 0:
            h2_max = sg_data[sg_data['H2_num_intervals']>0]['H2_max_persistence'].mean()
            print(f"         mean H2_max_pers (when present): {h2_max:.6f}")
except Exception as e:
    print(f"  Could not load H2 data: {e}")

# ============================================================
# TRACK 2: Local TDA for Classification
# ============================================================
print("\n" + "="*60)
print("TRACK 2: LOCAL TDA FEATURES FOR CLASSIFICATION")
print("="*60)

# Prepare features
local_features = [c for c in df.columns if c.startswith('local_H') and ('max_pers' in c or 'num' in c)]
print(f"Local TDA features ({len(local_features)}): {local_features}")

# Global TDA features for comparison
global_features = [c for c in df.columns if ('H1_' in c or 'H0_' in c or 'H2_' in c) and 
                   ('max_pers' in c or 'num_intervals' in c or 'sum_pers' in c) and
                   not c.startswith('local_')]
print(f"Global TDA features ({len(global_features)}): {global_features[:10]}...")

# Target: Space Group (top 10)
df_class = df.copy()
top_sgs = df_class['space_group'].value_counts().head(10).index.tolist()
df_class = df_class[df_class['space_group'].isin(top_sgs)]
y = df_class['space_group']

# Feature sets to compare
feature_sets = {
    'global_tda': [f for f in global_features if f in df_class.columns],
    'local_tda': [f for f in local_features if f in df_class.columns],
    'global_plus_local': [f for f in global_features + local_features if f in df_class.columns],
}

for name, feats in feature_sets.items():
    feats = [f for f in feats if f in df_class.columns]
    X = df_class[feats].fillna(0)
    # Remove zero-variance
    X = X.loc[:, X.var() > 1e-10]
    
    if len(X.columns) == 0:
        print(f"\n{name}: No valid features")
        continue
    
    pipe = Pipeline([
        ('scaler', StandardScaler()),
        ('clf', RandomForestClassifier(n_estimators=300, random_state=42, n_jobs=-1))
    ])
    
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    scores = cross_val_score(pipe, X, y, cv=cv, scoring='accuracy', n_jobs=-1)
    
    print(f"\n{name:20s}: Acc = {scores.mean():.4f} ± {scores.std():.4f} (n_features={len(X.columns)})")
    
    # Fit for importance
    pipe.fit(X, y)
    importances = pipe.named_steps['clf'].feature_importances_
    for feat, imp in sorted(zip(X.columns, importances), key=lambda x: -x[1])[:10]:
        print(f"    {feat:35s}: {imp:.4f}")

# Also try Sublattice classification
print("\n--- Sublattice Element Classification (top 10) ---")
top_subs = df['sublattice_element'].value_counts().head(10).index.tolist()
df_sub = df[df['sublattice_element'].isin(top_subs)].copy()
y_sub = df_sub['sublattice_element']

for name, feats in feature_sets.items():
    feats = [f for f in feats if f in df_sub.columns]
    X = df_sub[feats].fillna(0)
    X = X.loc[:, X.var() > 1e-10]
    
    if len(X.columns) == 0:
        continue
    
    pipe = Pipeline([
        ('scaler', StandardScaler()),
        ('clf', RandomForestClassifier(n_estimators=300, random_state=42, n_jobs=-1))
    ])
    
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    scores = cross_val_score(pipe, X, y_sub, cv=cv, scoring='accuracy', n_jobs=-1)
    
    print(f"\n{name:20s}: Acc = {scores.mean():.4f} ± {scores.std():.4f} (n_features={len(X.columns)})")

# Save results summary
summary = {
    'track1_sg127_stats': 'see console output',
    'track2_classification': {name: 'see console output' for name in feature_sets}
}

print("\n" + "="*60)
print("ANALYSIS COMPLETE")
print("="*60)
print(f"Plots saved to: {out_dir}")