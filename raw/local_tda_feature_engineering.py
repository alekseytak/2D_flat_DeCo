#!/usr/bin/env python3
"""
Track 2: Feature Engineering for Local TDA
Test local_H1_num + local_H2_num + local_H0_max_pers in downstream tasks:
1. Regression: flatness_score
2. Classification: sublattice_element, space_group
"""

import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.model_selection import cross_val_score, StratifiedKFold, KFold
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, LinearRegression, Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.feature_selection import SelectKBest, f_regression, f_classif
import warnings
warnings.filterwarnings("ignore")

repo_root = Path(__file__).resolve().parent

# Load data
pivot = pd.read_csv(repo_root / "data" / "tda_244" / "tda_244_pivot.csv")
local_tda = pd.read_csv(repo_root / "data" / "tda_244" / "tsne_local_tda.csv")

# Merge
df = pivot.merge(local_tda, on='material_id', how='left')
print(f"Total materials: {len(df)}")

# Define feature sets
local_features = [c for c in df.columns if c.startswith('local_H') and ('max_pers' in c or 'num' in c)]
global_features = [c for c in df.columns if ('H1_' in c or 'H0_' in c or 'H2_' in c) and 
                   ('max_pers' in c or 'num_intervals' in c or 'sum_pers' in c) and not c.startswith('local_')]

print(f"\nLocal features ({len(local_features)}): {local_features}")
print(f"Global features ({len(global_features)}): {global_features[:5]}...")

# Target: flatness_score
df_reg = df.dropna(subset=['flatness_score']).copy()
X_reg = df_reg[global_features + local_features].fillna(0)
y_reg = df_reg['flatness_score']

# Remove zero-variance
X_reg = X_reg.loc[:, X_reg.var() > 1e-10]
print(f"\nRegression features: {len(X_reg.columns)}")

# Feature sets to test
feature_sets = {
    'global_only': [f for f in global_features if f in X_reg.columns],
    'local_only': [f for f in local_features if f in X_reg.columns],
    'global_plus_local': [f for f in global_features + local_features if f in X_reg.columns],
    'key_local': ['local_H0_max_pers', 'local_H1_num', 'local_H2_num'],  # key trio
}

# Regression
print("\n" + "="*60)
print("REGRESSION: flatness_score")
print("="*60)

cv = KFold(n_splits=5, shuffle=True, random_state=42)
for name, feats in feature_sets.items():
    feats = [f for f in feats if f in X_reg.columns]
    if not feats:
        continue
    X = X_reg[feats]
    
    # Linear Regression
    pipe_lr = Pipeline([('scaler', StandardScaler()), ('reg', LinearRegression())])
    scores_lr = cross_val_score(pipe_lr, X, y_reg, cv=cv, scoring='r2', n_jobs=-1)
    
    # Random Forest
    pipe_rf = Pipeline([('scaler', StandardScaler()), ('reg', RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=-1))])
    scores_rf = cross_val_score(pipe_rf, X, y_reg, cv=cv, scoring='r2', n_jobs=-1)
    
    print(f"  {name:20s}: LR R² = {scores_lr.mean():.4f} ± {scores_lr.std():.4f} | RF R² = {scores_rf.mean():.4f} ± {scores_rf.std():.4f} (n={len(feats)})")

# Classification: Sublattice Element (top 10)
print("\n" + "="*60)
print("CLASSIFICATION: Sublattice Element (top 10)")
print("="*60)

top_subs = df['sublattice_element'].value_counts().head(10).index.tolist()
df_sub = df[df['sublattice_element'].isin(top_subs)].copy()
X_sub = df_sub[global_features + local_features].fillna(0)
y_sub = df_sub['sublattice_element']
X_sub = X_sub.loc[:, X_sub.var() > 1e-10]

cv_clf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
for name, feats in feature_sets.items():
    feats = [f for f in feats if f in X_sub.columns]
    if not feats:
        continue
    X = X_sub[feats]
    
    # Logistic Regression
    pipe_lr = Pipeline([('scaler', StandardScaler()), ('clf', LogisticRegression(max_iter=2000, random_state=42, class_weight='balanced', n_jobs=-1))])
    scores_lr = cross_val_score(pipe_lr, X, y_sub, cv=cv_clf, scoring='accuracy', n_jobs=-1)
    
    # Random Forest
    pipe_rf = Pipeline([('scaler', StandardScaler()), ('clf', RandomForestClassifier(n_estimators=300, random_state=42, n_jobs=-1, class_weight='balanced'))])
    scores_rf = cross_val_score(pipe_rf, X, y_sub, cv=cv_clf, scoring='accuracy', n_jobs=-1)
    
    print(f"  {name:20s}: LR Acc = {scores_lr.mean():.4f} ± {scores_lr.std():.4f} | RF Acc = {scores_rf.mean():.4f} ± {scores_rf.std():.4f} (n={len(feats)})")

# Classification: Space Group (top 10)
print("\n" + "="*60)
print("CLASSIFICATION: Space Group (top 10)")
print("="*60)

top_sgs = df['space_group'].value_counts().head(10).index.tolist()
df_sg = df[df['space_group'].isin(top_sgs)].copy()
X_sg = df_sg[global_features + local_features].fillna(0)
y_sg = df_sg['space_group']
X_sg = X_sg.loc[:, X_sg.var() > 1e-10]

for name, feats in feature_sets.items():
    feats = [f for f in feats if f in X_sg.columns]
    if not feats:
        continue
    X = X_sg[feats]
    
    pipe_rf = Pipeline([('scaler', StandardScaler()), ('clf', RandomForestClassifier(n_estimators=300, random_state=42, n_jobs=-1, class_weight='balanced'))])
    scores_rf = cross_val_score(pipe_rf, X, y_sg, cv=cv_clf, scoring='accuracy', n_jobs=-1)
    
    print(f"  {name:20s}: RF Acc = {scores_rf.mean():.4f} ± {scores_rf.std():.4f} (n={len(feats)})")

# Feature importance for best model (global_plus_local RF on Space Group)
print("\n" + "="*60)
print("FEATURE IMPORTANCE (Global+Local RF on Space Group)")
print("="*60)
pipe = Pipeline([('scaler', StandardScaler()), ('clf', RandomForestClassifier(n_estimators=500, random_state=42, n_jobs=-1, class_weight='balanced'))])
pipe.fit(X_sg, y_sg)
importances = pipe.named_steps['clf'].feature_importances_
for feat, imp in sorted(zip(X_sg.columns, importances), key=lambda x: -x[1])[:15]:
    print(f"  {feat:35s}: {imp:.4f}")

# Key local features only test
print("\n" + "="*60)
print("KEY LOCAL TRIO ONLY (local_H0_max_pers, local_H1_num, local_H2_num)")
print("="*60)
key_local = ['local_H0_max_pers', 'local_H1_num', 'local_H2_num']

# Regression
X_key = df_reg[key_local].fillna(0)
pipe_rf = Pipeline([('scaler', StandardScaler()), ('reg', RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=-1))])
scores = cross_val_score(pipe_rf, X_key, y_reg, cv=cv, scoring='r2', n_jobs=-1)
print(f"  Regression (RF): R² = {scores.mean():.4f} ± {scores.std():.4f}")

# Sublattice
X_key_sub = df_sub[key_local].fillna(0)
pipe_rf = Pipeline([('scaler', StandardScaler()), ('clf', RandomForestClassifier(n_estimators=300, random_state=42, n_jobs=-1, class_weight='balanced'))])
scores = cross_val_score(pipe_rf, X_key_sub, y_sub, cv=cv_clf, scoring='accuracy', n_jobs=-1)
print(f"  Sublattice (RF): Acc = {scores.mean():.4f} ± {scores.std():.4f}")

# Space Group
X_key_sg = df_sg[key_local].fillna(0)
pipe_rf = Pipeline([('scaler', StandardScaler()), ('clf', RandomForestClassifier(n_estimators=300, random_state=42, n_jobs=-1, class_weight='balanced'))])
scores = cross_val_score(pipe_rf, X_key_sg, y_sg, cv=cv_clf, scoring='accuracy', n_jobs=-1)
print(f"  Space Group (RF): Acc = {scores.mean():.4f} ± {scores.std():.4f}")

print("\nDone!")