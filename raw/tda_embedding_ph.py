#!/usr/bin/env python3
"""
Task 3: t-SNE + persistent homology on real embeddings.
Compare PH on t-SNE/PCA embeddings vs Phase D synthetic geometry.
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from sklearn.manifold import TSNE
from sklearn.decomposition import PCA
from ripser import ripser
from sklearn.neighbors import NearestNeighbors
from sklearn.model_selection import cross_val_score, StratifiedKFold, KFold
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
import warnings
warnings.filterwarnings("ignore")

# Try to import UMAP
try:
    from umap import UMAP
    HAS_UMAP = True
except ImportError:
    HAS_UMAP = False
    print("UMAP not available, using t-SNE and PCA only")

repo_root = Path(__file__).resolve().parent
out_dir = repo_root / "data" / "tda_6500" / "embedding_ph"
out_dir.mkdir(parents=True, exist_ok=True)

# ============================================================
# Load data
# ============================================================
df_6500 = pd.read_csv(repo_root / "data" / "tda_6500" / "tda_6500_pivot.csv")
df_6500 = df_6500.drop_duplicates(subset='material_id', keep='first')

# Load z_M embeddings
merged = pd.read_csv(repo_root / "data" / "tda_6500" / "merged_6500.csv")
merged = merged.drop_duplicates(subset='material_id', keep='first')
import json
merged['z_M_parsed'] = merged['z_M_parsed'].apply(json.loads)

# Align with df_6500
material_ids = df_6500['material_id'].tolist()
z_M_dict = dict(zip(merged['material_id'], merged['z_M_parsed']))
z_M_list = [z_M_dict[mid] for mid in material_ids if mid in z_M_dict]
X_embed = np.array(z_M_list)

print(f"Embedding matrix: {X_embed.shape}")
print(f"Materials with embeddings: {len(X_embed)}")

# ============================================================
# 1. Compute embeddings
# ============================================================

embeddings = {}

# t-SNE
print("Computing t-SNE...")
tsne = TSNE(n_components=3, perplexity=30, random_state=42, max_iter=1000)
X_tsne = tsne.fit_transform(X_embed)
print(f"t-SNE shape: {X_tsne.shape}")
embeddings['tsne'] = X_tsne

# UMAP (if available)
try:
    from umap import UMAP
    HAS_UMAP = True
except ImportError:
    HAS_UMAP = False

if HAS_UMAP:
    print("Computing UMAP...")
    umap = UMAP(n_components=3, n_neighbors=15, min_dist=0.1, random_state=42, metric='euclidean')
    X_umap = umap.fit_transform(X_embed)
    print(f"UMAP shape: {X_umap.shape}")
    embeddings['umap'] = X_umap
else:
    print("UMAP not available, skipping")

# PCA (as baseline)
print("Computing PCA...")
pca = PCA(n_components=3, random_state=42)
X_pca = pca.fit_transform(X_embed)
print(f"PCA shape: {X_pca.shape}, explained variance: {pca.explained_variance_ratio_.sum():.3f}")
embeddings['pca'] = X_pca

# Save embeddings
for name, emb in embeddings.items():
    emb_df = pd.DataFrame(emb, columns=[f'{name.upper()}1', f'{name.upper()}2', f'{name.upper()}3'])
    emb_df['material_id'] = material_ids
    emb_df.to_csv(out_dir / f"{name}_embedding.csv", index=False)

print("Embeddings saved.")

# ============================================================
# 2. Persistent Homology on Embeddings
# ============================================================

def extract_ph_features(points, max_radius=2.0, max_dim=2):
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

# Global PH on each embedding
for name, emb in embeddings.items():
    print(f"Running Ripser on {name.upper()} embedding...")
    ph = extract_ph_features(emb, max_radius=2.0, max_dim=2)
    print(f"{name.upper()} global PH: {ph}")

# Local PH on each embedding (30-NN)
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
    print(f"Local {name.upper()} PH saved: {len(local_df)} materials")

# ============================================================
# 3. Merge with Phase D features for comparison
# ============================================================

# Load Phase D features (montecarlo-256)
phase_d = df_6500[['material_id', 'flatness_score', 'binary_flat', 'space_group', 'formula']].copy()

# Phase D TDA features
phase_d_cols = [c for c in df_6500.columns if c.startswith(('H0_', 'H1_', 'H2_'))]
phase_d_tda = df_6500[['material_id'] + phase_d_cols].copy()

# Local features from each embedding
local_feature_dfs = {}
for name in embeddings.keys():
    local_path = out_dir / f"{name}_local_ph.csv"
    if local_path.exists():
        local_df = pd.read_csv(local_path)
        local_cols = [c for c in local_df.columns if c.startswith(('local_H0_', 'local_H1_', 'local_H2_'))]
        local_feature_dfs[name] = local_df[['material_id'] + local_cols].copy()
        print(f"Loaded {name} local features: {len(local_cols)} cols")

# Merge
comparison = phase_d.merge(df_6500[['material_id'] + phase_d_cols], on='material_id', how='left')
for name, local_df in local_feature_dfs.items():
    comparison = comparison.merge(local_df, on='material_id', how='left')

print(f"Comparison matrix: {len(comparison)} materials")
print(f"Columns: {len(comparison.columns)}")

# ============================================================
# 4. Compare features
# ============================================================

# Build feature groups dynamically
feature_groups = {
    'Phase D montecarlo-256': {
        'H1_count': 'H1_count',
        'H1_max_pers': 'H1_max_pers',
        'H2_count': 'H2_count',
        'H2_max_pers': 'H2_max_pers',
    }
}

# Add local features for each embedding
for name in embeddings.keys():
    feature_groups[f'{name.upper()} local'] = {
        'H1_count': f'local_H1_num',
        'H1_max_pers': f'local_H1_max_pers',
        'H2_count': f'local_H2_num',
        'H2_max_pers': f'local_H2_max_pers',
    }

# Correlation matrix between methods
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
# 5. Classification comparison
# ============================================================

print("\n" + "="*60)
print("CLASSIFICATION COMPARISON: binary_flat")
print("="*60)

X_comparison = comparison.drop(columns=['material_id', 'flatness_score', 'binary_flat', 'space_group', 'formula'], errors='ignore')
y_binary = comparison['binary_flat']
y_cont = comparison['flatness_score']

# Fill NaN
X_comparison = X_comparison.fillna(0)
X_comparison = X_comparison.loc[:, X_comparison.var() > 1e-10]

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

# Build feature sets dynamically
feature_sets = {
    'Phase_D_only': [c for c in phase_d_cols if c in X_comparison.columns],
}

for name in embeddings.keys():
    local_cols = [c for c in X_comparison.columns if c.startswith(f'local_H') and name in c.lower()]
    if local_cols:
        feature_sets[f'{name.upper()}_local_only'] = local_cols

feature_sets['Phase_D_plus_all_local'] = [c for c in phase_d_cols + [c for c in X_comparison.columns if c.startswith('local_H')] if c in X_comparison.columns]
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

# Regression comparison
print("\n" + "="*60)
print("REGRESSION COMPARISON: flatness_score")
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

# ============================================================
# 6. Save comparison data
# ============================================================
comparison.to_csv(out_dir / "embedding_vs_geometry_comparison.csv", index=False)
print(f"\nComparison matrix saved to {out_dir}/embedding_vs_geometry_comparison.csv")

print("\nDone!")