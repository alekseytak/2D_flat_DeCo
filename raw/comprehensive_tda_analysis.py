#!/usr/bin/env python3
"""
Comprehensive TDA analysis for 244 materials:
1. Binary classification: binary_flatness=1 vs 0 (AUC comparison)
2. PCA/t-SNE embedding + ripser on real embedding cloud
3. Space group / kagome_flag analysis
4. Higher num_points (128, 256) for Simple/Monte Carlo
"""

from __future__ import annotations

import json
import numpy as np
import pandas as pd
from pathlib import Path
from ripser import ripser
from sklearn.manifold import TSNE
from sklearn.decomposition import PCA
from sklearn.model_selection import cross_val_score, StratifiedKFold
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from scipy import stats
from scipy.stats import pointbiserialr
import warnings
warnings.filterwarnings("ignore")


def load_data():
    """Load pivot table and flatness data."""
    repo_root = Path(__file__).resolve().parent
    
    pivot = pd.read_csv(repo_root / "data" / "tda_244" / "tda_244_pivot.csv")
    
    flatness_df = pd.read_csv(repo_root / "4.Compound_flatness_calculation" / "All_mat_new_test_score_with_horz_flat_index.csv")
    # Only keep columns we need from flatness (binary_flatness), drop space_group/formula to avoid merge conflicts
    kagome_info = flatness_df[['ID', 'binary_flatness']].drop_duplicates()
    kagome_info = kagome_info.rename(columns={'ID': 'material_id'})
    
    pivot = pivot.merge(kagome_info, on='material_id', how='left')
    
    print(f"Loaded pivot: {len(pivot)} materials")
    print(f"Binary flatness distribution: {pivot['binary_flatness'].value_counts().to_dict()}")
    print(f"Space groups: {pivot['space_group'].nunique()}")
    
    return pivot, repo_root


def binary_classification(pivot: pd.DataFrame):
    """Task 1: Regression on flatness_score + Space Group classification."""
    print("\n" + "="*60)
    print("TASK 1: REGRESSION (flatness_score) + SPACE GROUP CLASSIFICATION")
    print("="*60)
    
    df = pivot.dropna(subset=['flatness_score']).copy()
    
    # ---- Regression on flatness_score ----
    print("\n  REGRESSION: Predicting flatness_score from TDA features")
    
    feature_sets = {
        'simple_tda': ['simple_H1_num_intervals', 'simple_H1_max_persistence', 'simple_H1_sum_persistence',
                       'simple_H1_mean_persistence', 'simple_H1_num_finite'],
        'montecarlo_tda': ['montecarlo_H1_num_intervals', 'montecarlo_H1_max_persistence', 'montecarlo_H1_sum_persistence',
                           'montecarlo_H1_mean_persistence', 'montecarlo_H1_num_finite'],
        'ulam_tda': ['ulam_H1_max_persistence', 'ulam_H1_mean_persistence', 'ulam_H1_sum_persistence'],
        'all_tda': ['simple_H1_num_intervals', 'simple_H1_max_persistence', 'simple_H1_sum_persistence',
                    'montecarlo_H1_num_intervals', 'montecarlo_H1_max_persistence', 'montecarlo_H1_sum_persistence',
                    'ulam_H1_max_persistence', 'ulam_H1_mean_persistence', 'ulam_H1_sum_persistence'],
    }
    
    from sklearn.model_selection import cross_val_score, KFold
    from sklearn.metrics import r2_score, mean_squared_error
    
    cv = KFold(n_splits=5, shuffle=True, random_state=42)
    y = df['flatness_score']
    
    for name, features in feature_sets.items():
        avail = [f for f in features if f in df.columns]
        if len(avail) == 0:
            continue
            
        X = df[avail].fillna(0)
        
        pipe = Pipeline([
            ('scaler', StandardScaler()),
            ('reg', LinearRegression())
        ])
        
        try:
            # R2 score
            scores = cross_val_score(pipe, X, y, cv=cv, scoring='r2', n_jobs=-1)
            print(f"  {name:20s}: R² = {scores.mean():.4f} ± {scores.std():.4f}")
            
            # Fit on all data for feature importance
            pipe.fit(X, y)
            for feat, coef in zip(avail, pipe.named_steps['reg'].coef_):
                if abs(coef) > 0.01:
                    print(f"    {feat:35s}: coef = {coef:+.4f}")
        except Exception as e:
            print(f"  {name:20s}: ERROR - {e}")
    
    # ---- Space Group Classification (top 10 SGs) ----
    print("\n  CLASSIFICATION: Top 10 Space Groups (multi-class)")
    df_sg = df.copy()
    top_sgs = df_sg['space_group'].value_counts().head(10).index.tolist()
    df_sg = df_sg[df_sg['space_group'].isin(top_sgs)]
    
    if len(df_sg) > 100:
        X_sg = df_sg[[c for c in df_sg.columns if 'H1_' in c and ('max_pers' in c or 'num_intervals' in c or 'sum_pers' in c)]].fillna(0)
        y_sg = df_sg['space_group']
        
        # Only use features with variance
        X_sg = X_sg.loc[:, X_sg.var() > 1e-10]
        
        if X_sg.shape[1] > 0:
            pipe = Pipeline([
                ('scaler', StandardScaler()),
                ('clf', RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1))
            ])
            
            try:
                scores = cross_val_score(pipe, X_sg, y_sg, cv=StratifiedKFold(n_splits=3, shuffle=True, random_state=42), 
                                        scoring='accuracy', n_jobs=-1)
                print(f"  Space Group (top 10): Accuracy = {scores.mean():.4f} ± {scores.std():.4f}")
                
                # Fit for feature importance
                pipe.fit(X_sg, y_sg)
                for feat, imp in sorted(zip(X_sg.columns, pipe.named_steps['clf'].feature_importances_), key=lambda x: -x[1])[:10]:
                    print(f"    {feat:35s}: importance = {imp:.4f}")
            except Exception as e:
                print(f"  Space Group Classification: ERROR - {e}")
    
    # ---- Sublattice Element Classification ----
    print("\n  CLASSIFICATION: Sublattice Element (top 10)")
    top_subs = df['sublattice_element'].value_counts().head(10).index.tolist()
    df_sub = df[df['sublattice_element'].isin(top_subs)]
    
    if len(df_sub) > 100:
        X_sub = df_sub[[c for c in df_sub.columns if 'H1_' in c and ('max_pers' in c or 'num_intervals' in c or 'sum_pers' in c)]].fillna(0)
        X_sub = X_sub.loc[:, X_sub.var() > 1e-10]
        y_sub = df_sub['sublattice_element']
        
        if X_sub.shape[1] > 0:
            pipe = Pipeline([
                ('scaler', StandardScaler()),
                ('clf', RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1))
            ])
            
            try:
                scores = cross_val_score(pipe, X_sub, y_sub, cv=StratifiedKFold(n_splits=3, shuffle=True, random_state=42),
                                        scoring='accuracy', n_jobs=-1)
                print(f"  Sublattice (top 10): Accuracy = {scores.mean():.4f} ± {scores.std():.4f}")
                
                pipe.fit(X_sub, y_sub)
                for feat, imp in sorted(zip(X_sub.columns, pipe.named_steps['clf'].feature_importances_), key=lambda x: -x[1])[:10]:
                    print(f"    {feat:35s}: importance = {imp:.4f}")
            except Exception as e:
                print(f"  Sublattice Classification: ERROR - {e}")


def embedding_analysis(pivot: pd.DataFrame, repo_root: Path):
    """Task 2: PCA/t-SNE embedding of z_M vectors + ripser."""
    print("\n" + "="*60)
    print("TASK 2: EMBEDDING ANALYSIS (PCA + t-SNE) + RIPSER")
    print("="*60)
    
    fp_path = repo_root / "5.Sublattice_extraction_and_vectorization" / "244_fingerprint_reduced_lattice_DOS_only_flatmaterials.json"
    with open(fp_path, 'r') as f:
        fingerprints = json.load(f)
    
    def fingerprint_to_vector(fp: list, target_dim: int = 64) -> np.ndarray:
        arr = np.array(fp, dtype=float)
        if len(arr) <= target_dim:
            return arr
        stride = len(arr) // target_dim
        indices = np.arange(0, len(arr), stride)[:target_dim]
        return arr[indices]
    
    material_ids = []
    vectors = []
    for mat_id, fp_data in fingerprints.items():
        if "structure_fingerprint" in fp_data:
            material_ids.append(mat_id)
            vectors.append(fingerprint_to_vector(fp_data["structure_fingerprint"], target_dim=64))
    
    X = np.array(vectors)
    print(f"  Fingerprint matrix: {X.shape}")
    
    # PCA
    print("  Running PCA...")
    pca = PCA(n_components=10, random_state=42)
    X_pca = pca.fit_transform(X)
    print(f"  PCA shape: {X_pca.shape}, explained variance: {pca.explained_variance_ratio_.sum():.3f}")
    
    # t-SNE on PCA
    print("  Running t-SNE...")
    tsne = TSNE(n_components=3, perplexity=30, random_state=42, max_iter=1000)
    X_tsne = tsne.fit_transform(X_pca)
    print(f"  t-SNE shape: {X_tsne.shape}")
    
    # Save embeddings
    emb_df = pd.DataFrame(X_tsne, columns=['TSNE1', 'TSNE2', 'TSNE3'])
    emb_df['material_id'] = material_ids
    emb_df.to_csv(repo_root / "data" / "tda_244" / "tsne_embedding.csv", index=False)
    
    # Ripser on global t-SNE cloud
    print("  Running Ripser on global t-SNE cloud...")
    result = ripser(X_tsne, maxdim=2, thresh=2.0)
    diagrams = result["dgms"]
    
    print(f"\n  Global t-SNE Cloud Persistence:")
    for dim in range(3):
        if dim < len(diagrams) and diagrams[dim] is not None and len(diagrams[dim]) > 0:
            diag = diagrams[dim]
            finite = diag[np.isfinite(diag[:, 1])]
            if len(finite) > 0:
                pers = finite[:, 1] - finite[:, 0]
                print(f"    H{dim}: {len(diag)} intervals, {len(finite)} finite")
                print(f"         max_pers={np.max(pers):.4f}, mean_pers={np.mean(pers):.4f}")
            else:
                print(f"    H{dim}: {len(diag)} intervals (all infinite)")
        else:
            print(f"    H{dim}: empty")
    
    # Local TDA: k-neighborhoods on t-SNE
    print("\n  Computing local TDA (30-nearest neighbors)...")
    from sklearn.neighbors import NearestNeighbors
    
    nn = NearestNeighbors(n_neighbors=30, metric='euclidean')
    nn.fit(X_tsne)
    
    local_features = []
    for i, mat_id in enumerate(material_ids):
        distances, indices = nn.kneighbors(X_tsne[i:i+1])
        local_points = X_tsne[indices[0]]
        
        try:
            local_result = ripser(local_points, maxdim=2, thresh=1.0)
            local_diagrams = local_result["dgms"]
            
            feat = {'material_id': mat_id}
            for dim in range(3):
                if dim < len(local_diagrams) and local_diagrams[dim] is not None and len(local_diagrams[dim]) > 0:
                    diag = local_diagrams[dim]
                    finite = diag[np.isfinite(diag[:, 1])]
                    if len(finite) > 0:
                        pers = finite[:, 1] - finite[:, 0]
                        feat[f'local_H{dim}_num'] = len(diag)
                        feat[f'local_H{dim}_max_pers'] = float(np.max(pers))
                        feat[f'local_H{dim}_mean_pers'] = float(np.mean(pers))
                    else:
                        feat[f'local_H{dim}_num'] = len(diag)
                        feat[f'local_H{dim}_max_pers'] = 0.0
                        feat[f'local_H{dim}_mean_pers'] = 0.0
                else:
                    feat[f'local_H{dim}_num'] = 0
                    feat[f'local_H{dim}_max_pers'] = 0.0
                    feat[f'local_H{dim}_mean_pers'] = 0.0
            local_features.append(feat)
        except Exception as e:
            pass
    
    local_df = pd.DataFrame(local_features)
    local_df.to_csv(repo_root / "data" / "tda_244" / "tsne_local_tda.csv", index=False)
    print(f"  Saved local TDA for {len(local_df)} materials")
    
    return local_df


def space_group_kagome_analysis(pivot: pd.DataFrame):
    """Task 3: Analysis by space_group and kagome_flag (binary_flatness)."""
    print("\n" + "="*60)
    print("TASK 3: SPACE GROUP / KAGOME FLAG ANALYSIS")
    print("="*60)
    
    df = pivot.dropna(subset=['binary_flatness']).copy()
    df['binary_flatness'] = df['binary_flatness'].astype(int)
    
    print(f"  Materials with binary_flatness: {len(df)}")
    print(f"  Flat (1): {(df['binary_flatness']==1).sum()}, Non-flat (0): {(df['binary_flatness']==0).sum()}")
    
    # TDA features to test
    tda_features = [c for c in df.columns if 'H1_' in c and ('max_pers' in c or 'num_intervals' in c or 'sum_pers' in c)]
    
    # Compare flat vs non-flat
    print("\n  TDA features: Flat vs Non-flat (Mann-Whitney U test)")
    for feat in tda_features:
        flat_vals = df[df['binary_flatness']==1][feat].dropna()
        nonflat_vals = df[df['binary_flatness']==0][feat].dropna()
        if len(flat_vals) > 10 and len(nonflat_vals) > 10:
            stat, p = stats.mannwhitneyu(flat_vals, nonflat_vals, alternative='two-sided')
            diff = flat_vals.mean() - nonflat_vals.mean()
            sig = '***' if p<0.001 else '**' if p<0.01 else '*' if p<0.05 else ''
            print(f"    {feat:35s}: flat={flat_vals.mean():.4f}, non-flat={nonflat_vals.mean():.4f}, diff={diff:+.4f}, p={p:.4f} {sig}")
    
    # Point-biserial correlation
    print("\n  Point-biserial correlation with binary_flatness:")
    for feat in tda_features:
        vals = pd.to_numeric(df[feat], errors='coerce')
        y = df['binary_flatness']
        valid = vals.notna()
        if valid.sum() > 50:
            r, p = pointbiserialr(vals[valid], y[valid])
            print(f"    {feat:35s}: r_pb={r:.4f}, p={p:.4f}")
    
    # By space group (top 20)
    print("\n  Top 20 Space Groups by count:")
    sg_counts = df['space_group'].value_counts().head(20)
    for sg, cnt in sg_counts.items():
        sg_df = df[df['space_group']==sg]
        flat_rate = sg_df['binary_flatness'].mean()
        print(f"    SG {sg:3d}: n={cnt:3d}, flat_rate={flat_rate:.2f}")
    
    # TDA by space group (n>10)
    print("\n  TDA features by Space Group (n>10, top 10 by mean):")
    for feat in ['simple_H1_max_persistence', 'simple_H1_num_intervals', 'montecarlo_H1_max_persistence', 'ulam_H1_max_persistence']:
        if feat in df.columns:
            sg_stats = df.groupby('space_group')[feat].agg(['mean', 'count']).query('count > 10').sort_values('mean', ascending=False)
            print(f"\n  {feat} (top 10 SGs):")
            for sg, row in sg_stats.head(10).iterrows():
                print(f"    SG {sg:3d}: mean={row['mean']:.4f}, n={int(row['count'])}")


def high_num_points_analysis(pivot: pd.DataFrame, repo_root: Path):
    """Task 4: Higher num_points (128, 256) for Simple/Monte Carlo."""
    print("\n" + "="*60)
    print("TASK 4: HIGHER NUM_POINTS (128, 256) FOR SIMPLE/MONTECARLO")
    print("="*60)
    
    fp_path = repo_root / "5.Sublattice_extraction_and_vectorization" / "244_fingerprint_reduced_lattice_DOS_only_flatmaterials.json"
    with open(fp_path, 'r') as f:
        fingerprints = json.load(f)
    
    def fingerprint_to_vector(fp: list, target_dim: int = 32) -> np.ndarray:
        arr = np.array(fp, dtype=float)
        if len(arr) <= target_dim:
            return arr
        stride = len(arr) // target_dim
        indices = np.arange(0, len(arr), stride)[:target_dim]
        return arr[indices]
    
    def generate_point_cloud(z_m: np.ndarray, mode: str, num_points: int, random_seed: int = 42) -> np.ndarray:
        z = np.asarray(z_m, dtype=float).reshape(-1)
        if z.size == 0:
            raise ValueError("z_m is empty")
        dim = 2 if z.size <= 2 else 3
        k = min(dim, z.size)
        basis = z[:k].astype(float, copy=False)
        mean_z = float(z.mean())
        std_z = float(np.std(z) + 1e-12)
        
        if mode == "simple":
            t = np.linspace(0.0, 1.0, num_points, dtype=float)
            pts = np.zeros((num_points, dim), dtype=float)
            for d in range(dim):
                a = float(basis[d]) if d < basis.size else mean_z
                freq = 1.0 + 0.25 * (d + 1)
                phase = 0.15 * (d + 1) + 0.03 * mean_z
                pts[:, d] = np.sin(2.0 * np.pi * freq * t + phase) * a + (mean_z / (d + 1))
            pts += 1e-6 * np.arange(num_points, dtype=float)[:, None]
            return pts
        elif mode == "montecarlo":
            rng = np.random.default_rng(random_seed)
            t = np.linspace(0.0, 1.0, num_points, dtype=float)
            pts = np.zeros((num_points, dim), dtype=float)
            noise_amp = 0.15 * std_z
            for d in range(dim):
                a = float(basis[d]) if d < basis.size else mean_z
                freq = 1.0 + 0.33 * (d + 1)
                phase = 0.07 * (d + 1) + 0.02 * mean_z
                mean_curve = np.sin(2.0 * np.pi * freq * t + phase) * a + (mean_z / (d + 2))
                pts[:, d] = mean_curve + noise_amp * rng.normal(loc=0.0, scale=1.0, size=num_points)
            pts += 1e-6 * np.arange(num_points, dtype=float)[:, None]
            return pts
        else:
            raise ValueError(f"Unknown mode: {mode}")
    
    def compute_persistence(points: np.ndarray, max_radius: float = 1.0, max_dimension: int = 2) -> dict:
        result = ripser(points, maxdim=max_dimension, thresh=max_radius)
        diagrams = result["dgms"]
        features = {}
        for dim in range(max_dimension + 1):
            if dim < len(diagrams) and diagrams[dim] is not None and len(diagrams[dim]) > 0:
                diag = diagrams[dim]
                finite = diag[np.isfinite(diag[:, 1])]
                if len(finite) > 0:
                    pers = finite[:, 1] - finite[:, 0]
                    features[f'H{dim}_num_intervals'] = len(diag)
                    features[f'H{dim}_num_finite'] = len(finite)
                    features[f'H{dim}_max_persistence'] = float(np.max(pers))
                    features[f'H{dim}_mean_persistence'] = float(np.mean(pers))
                    features[f'H{dim}_sum_persistence'] = float(np.sum(pers))
                else:
                    features[f'H{dim}_num_intervals'] = len(diag)
                    features[f'H{dim}_num_finite'] = 0
                    for k in ['max_persistence', 'mean_persistence', 'sum_persistence']:
                        features[f'H{dim}_{k}'] = 0.0
            else:
                features[f'H{dim}_num_intervals'] = 0
                features[f'H{dim}_num_finite'] = 0
                for k in ['max_persistence', 'mean_persistence', 'sum_persistence']:
                    features[f'H{dim}_{k}'] = 0.0
        return features
    
    # Sample materials (subset for speed - 200 materials)
    sample_ids = list(fingerprints.keys())[:200]
    print(f"  Testing on {len(sample_ids)} materials...")
    
    for num_points in [128, 256]:
        print(f"\n  === num_points = {num_points} ===")
        for mode in ['simple', 'montecarlo']:
            print(f"    {mode}...", end=" ", flush=True)
            
            all_features = []
            for mat_id in sample_ids:
                fp_data = fingerprints[mat_id]
                if "structure_fingerprint" not in fp_data:
                    continue
                z_m = fingerprint_to_vector(fp_data["structure_fingerprint"], target_dim=32)
                try:
                    points = generate_point_cloud(z_m, mode=mode, num_points=num_points, random_seed=42)
                    feats = compute_persistence(points, max_radius=1.0, max_dimension=2)
                    feats['material_id'] = mat_id
                    all_features.append(feats)
                except Exception as e:
                    pass
            
            if all_features:
                feat_df = pd.DataFrame(all_features)
                print(f"done ({len(feat_df)} materials)")
                
                # Summary
                for dim in [0, 1, 2]:
                    cols = [c for c in feat_df.columns if c.startswith(f'H{dim}_')]
                    if cols:
                        print(f"      H{dim}:")
                        for c in cols:
                            vals = pd.to_numeric(feat_df[c], errors='coerce').dropna()
                            if len(vals) > 0:
                                print(f"        {c}: mean={vals.mean():.4f}, std={vals.std():.4f}, max={vals.max():.4f}")
                
                # Save
                feat_df.to_csv(repo_root / "data" / "tda_244" / f"high_npoints_{mode}_{num_points}.csv", index=False)
            else:
                print("failed")


def main():
    pivot, repo_root = load_data()
    
    # Task 1: Binary classification
    binary_classification(pivot)
    
    # Task 2: Embedding analysis
    embedding_analysis(pivot, repo_root)
    
    # Task 3: Space group / kagome analysis
    space_group_kagome_analysis(pivot)
    
    # Task 4: Higher num_points
    high_num_points_analysis(pivot, repo_root)
    
    print("\n" + "="*60)
    print("ALL TASKS COMPLETED")
    print("="*60)


if __name__ == "__main__":
    main()