#!/usr/bin/env python3
"""
Task 3: PH on existing embeddings (t-SNE, PCA)
"""

import pandas as pd
import numpy as np
from pathlib import Path
from ripser import ripser
from sklearn.neighbors import NearestNeighbors
from sklearn.model_selection import cross_val_score, StratifiedKFold, KFold
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
import warnings
warnings.filterwarnings("ignore")

repo_root = Path(__file__).resolve().parent
out_dir = repo_root / "data" / "tda_6500" / "embedding_ph"
out_dir.mkdir(parents=True, exist_ok=True)

# ============================================================
# Load data
# ============================================================
df_6500 = pd.read_csv(repo_root / "data" / "tda_6500" / "tda_6500_pivot.csv")
df_6500 = df_6500.drop_duplicates(subset='material_id', keep='first')

material_ids = df_6500['material_id'].tolist()

# Load embeddings
embeddings = {}
for name in ['tsne', 'pca']:
    path = out_dir / f"{name}_embedding.csv"
    if path.exists():
        df = pd.read_csv(path)
        emb = df[[f'{name.upper()}1', f'{name.upper()}2', f'{name.upper()}3']].values
        embeddings[name] = emb
        print(f"Loaded {name}: {emb.shape}")

print(f"Embeddings: {list(embeddings.keys())}")

# ============================================================
# PH on embeddings
# ============================================================

def extract_ph_features(points, max_radius=2.0, max_dim=2):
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

# Global PH
global_ph = {}
for name, emb in embeddings.items():
    print(f"Running Ripser on {name.upper()}...")
    ph = extract_ph_features(emb, max_radius=2.0, max_dim=2)
    global_ph[name] = ph
    print(f"  {name} global PH: {ph}")

# Local PH (30-NN)
local_dfs = {}
for name, emb in embeddings.items():
    print(f"Running local PH on {name.upper()} (30-NN)...")
    nn = NearestNeighbors(n_neighbors=30, metric='euclidean')
    nn.fit(emb)
    
    local_features = []
    for i, mat_id in enumerate(material_ids):
        distances, indices = nn.kneighbors(emb[i:i+1])
        local_points = emb[indices[0]]
        local_ph = extract_ph_features(local_points, max_radius=1.0, max_dim=2)
        local_ph['material_id'] = mat_id
        local_features.append(local_ph)
    
    local_df = pd.DataFrame(local_features)
    local_df.to_csv(out_dir / f"{name}_local_ph.csv", index=False)
    print(f"  Local {name.upper()} PH saved: {len(local_df)} materials")

# ============================================================
# Merge with Phase D features
# ============================================================

phase_d = df_6500[['material_id', 'flatness_score', 'binary_flat', 'space_group', 'formula']].copy()
phase_d_cols = [c for c in df_6500.columns if c.startswith(('H0_', 'H1_', 'H2_'))]
phase_d_tda = df_6500[['material_id'] + phase_d_cols].copy()

comparison = phase_d.merge(phase_d_tda, on='material_id', how='left')

for name in embeddings.keys():
    local_path = out_dir / f"{name}_local_ph.csv"
    if local_path.exists():
        local_df = pd.read_csv(local_path)
        local_cols = [c for c in local_df.columns if c.startswith(('local_H0_', 'local_H1_', 'local_H2_'))]
        local_df = local_df[['material_id'] + local_cols]
        comparison = comparison.merge(local_df, on='material_id', how='left')
        print(f"Merged {name} local features: {len(local_cols)} cols")

print(f"Comparison matrix: {len(comparison)} materials, {len(comparison.columns)} columns")

# ============================================================
# Compare features
# ============================================================

feature_groups = {
    'Phase D montecarlo-256': {
        'H1_count': 'H1_count',
        'H1_max_pers': 'H1_max_pers',
        'H2_count': 'H2_count',
        'H2_max_pers': 'H2_max_pers',
    }
}

for name in embeddings.keys():
    feature_groups[f'{name.upper()} local'] = {
        'H1_count': 'local_H1_num',
        'H1_max_pers': 'local_H1_max_pers',
        'H2_count': 'local_H2_num',
        'H2_max_pers': 'local_H2_max_pers',
    }

for name, feats in feature_groups.items():
    print(f"\n=== {name} ===")
    for k, col in feats.items():
        if col in comparison.columns:
            vals = pd.to_numeric(comparison[col], errors='coerce').dropna()
            if len(vals) > 0:
                print(f"  {k}: mean={vals.mean():.6f}, std={vals.std():.6f}, zero%={(vals==0).mean()*100:.1f}%")

# Cross-method correlations
print("\n=== Cross-method correlations (H1_max_pers) ===")
method_names = list(feature_groups.keys())
for i, n1 in enumerate(method_names):
    for n2 in method_names[i+1:]:
        c1 = feature_groups[n1].get('H1_max_pers')
        c2 = feature_groups[n2].get('H1_max_pers')
        if c1 in comparison.columns and c2 in comparison.columns:
            v1 = pd.to_numeric(comparison[c1], errors='coerce')
            v2 = pd.to_numeric(comparison[c2], errors='coerce')
            valid = v1.notna() & v2.notna()
            if valid.sum() > 10:
                corr = v1[valid].corr(v2[valid])
                print(f"  {n1} vs {n2}: r = {corr:.4f} (n={valid.sum()})")

# ============================================================
# Classification/Regression comparison
# ============================================================

print("\n" + "="*60)
print("CLASSIFICATION: binary_flat")
print("="*60)

X_comparison = comparison.drop(columns=['material_id', 'flatness_score', 'binary_flat', 'space_group', 'formula'], errors='ignore')
y_binary = comparison['binary_flat']
y_cont = comparison['flatness_score']

X_comparison = X_comparison.fillna(0)
X_comparison = X_comparison.loc[:, X_comparison.var() > 1e-10]

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

# Build feature sets dynamically
feature_sets = {
    'Phase_D_only': [c for c in phase_d_cols if c in X_comparison.columns],
}

for name in embeddings.keys():
    local_cols = [c for c in X_comparison.columns if c.startswith(f'local_') and name in c.lower()]
    feature_sets[f'{name.upper()}_local_only'] = local_cols

feature_sets['Phase_D_plus_TSNE'] = [c for c in phase_d_cols + [c for c in X_comparison.columns if c.startswith('local_') and 'tsne' in c.lower()] if c in X_comparison.columns]
feature_sets['All'] = [c for c in X_comparison.columns]

for name, feats in feature_sets.items():
    if not feats:
        continue
    X = X_comparison[feats]
    
    pipe = Pipeline([
        ('scaler', StandardScaler()),
        ('clf', RandomForestClassifier(n_estimators=300, random_state=42, n_jobs=-1, class_weight='balanced'))
    ])
    
    scores = cross_val_score(pipe, X, y_binary, cv=cv, scoring='roc_auc', n_jobs=-1)
    print(f"  {name:25s}: AUC = {scores.mean():.4f} ± {scores.std():.4f} (n_feats={len(feats)})")

# Regression
print("\n" + "="*60)
print("REGRESSION: flatness_score")
print("="*60)

cv_reg = KFold(n_splits=5, shuffle=True, random_state=42)

for name, feats in feature_sets.items():
    if not feats:
        continue
    X = X_comparison[feats]
    
    pipe = Pipeline([
        ('scaler', StandardScaler()),
        ('reg', RandomForestRegressor(n_estimators=300, random_state=42, n_jobs=-1))
    ])
    
    scores = cross_val_score(pipe, X, y_cont, cv=cv_reg, scoring='r2', n_jobs=-1)
    print(f"  {name:25s}: R² = {scores.mean():.4f} ± {scores.std():.4f} (n_feats={len(feats)})")

# Save comparison
comparison.to_csv(out_dir / "embedding_vs_geometry_comparison.csv", index=False)
print(f"\nComparison saved to {out_dir}/embedding_vs_geometry_comparison.csv")

print("\nDone!")