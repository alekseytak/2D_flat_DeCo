#!/usr/bin/env python3
"""
Task 1: Classification and regression analysis on full 6500 dataset TDA features.
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from sklearn.model_selection import cross_val_score, StratifiedKFold, KFold
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, LinearRegression, Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.metrics import roc_auc_score, roc_curve, confusion_matrix, accuracy_score
from sklearn.feature_selection import SelectKBest, f_classif, f_regression
import warnings
warnings.filterwarnings("ignore")

repo_root = Path(__file__).resolve().parent
out_dir = repo_root / "data" / "tda_6500" / "classification"
out_dir.mkdir(parents=True, exist_ok=True)

# Load TDA features
df = pd.read_csv(repo_root / "data" / "tda_6500" / "tda_6500_pivot.csv")

print(f"Loaded {len(df)} rows")
print(f"Unique materials: {df['material_id'].nunique()}")

# Deduplicate by material_id (keep first)
df = df.drop_duplicates(subset='material_id', keep='first')
print(f"After dedup: {len(df)} materials")

# Check binary flat distribution
print(f"Binary flat distribution: {df['binary_flat'].value_counts().to_dict()}")
print(f"Flatness score range: {df['flatness_score'].min():.4f} - {df['flatness_score'].max():.4f}")

# Prepare features and targets
feature_cols = [c for c in df.columns if c.startswith(('H0_', 'H1_', 'H2_'))]
print(f"Feature columns ({len(feature_cols)}): {feature_cols}")

X = df[feature_cols].fillna(0)
y_binary = df['binary_flat']
y_cont = df['flatness_score']

# Remove zero-variance features
X = X.loc[:, X.var() > 1e-10]
print(f"Features after variance filter: {len(X.columns)}")

# ============================================================
# CLASSIFICATION: binary_flat
# ============================================================
print("\n" + "="*60)
print("CLASSIFICATION: binary_flat")
print("="*60)

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

models = {
    'LogisticRegression': Pipeline([
        ('scaler', StandardScaler()),
        ('clf', LogisticRegression(max_iter=2000, random_state=42, class_weight='balanced', n_jobs=-1))
    ]),
    'RandomForest': Pipeline([
        ('scaler', StandardScaler()),
        ('clf', RandomForestClassifier(n_estimators=300, random_state=42, n_jobs=-1, class_weight='balanced'))
    ]),
}

results = {}
for name, pipe in models.items():
    print(f"\n{name}:")
    
    # ROC-AUC
    scores = cross_val_score(pipe, X, y_binary, cv=cv, scoring='roc_auc', n_jobs=-1)
    print(f"  ROC-AUC: {scores.mean():.4f} ± {scores.std():.4f}")
    
    # Accuracy
    scores_acc = cross_val_score(pipe, X, y_binary, cv=cv, scoring='accuracy', n_jobs=-1)
    print(f"  Accuracy: {scores_acc.mean():.4f} ± {scores_acc.std():.4f}")
    
    # Fit for feature importance
    pipe.fit(X, y_binary)
    
    if name == 'RandomForest':
        importances = pipe.named_steps['clf'].feature_importances_
        for feat, imp in sorted(zip(X.columns, importances), key=lambda x: -x[1])[:15]:
            print(f"    {feat:30s}: {imp:.4f}")
    else:
        coefs = pipe.named_steps['clf'].coef_[0]
        for feat, coef in sorted(zip(X.columns, coefs), key=lambda x: -abs(x[1]))[:15]:
            print(f"    {feat:30s}: {coef:+.4f}")
    
    results[name] = pipe

# ROC Curve for best model
best_pipe = results['RandomForest']
y_pred_proba = cross_val_score(best_pipe, X, y_binary, cv=cv, method='predict_proba', n_jobs=-1) if hasattr(cross_val_score, 'method') else None

# Manual ROC with cross-validation
from sklearn.model_selection import cross_val_predict
y_proba = cross_val_predict(best_pipe, X, y_binary, cv=cv, method='predict_proba', n_jobs=-1)[:, 1]
fpr, tpr, _ = roc_curve(y_binary, y_proba)
auc = roc_auc_score(y_binary, y_proba)

# Plot ROC
plt.figure(figsize=(6, 5))
plt.plot(fpr, tpr, label=f'RandomForest (AUC = {auc:.3f})')
plt.plot([0, 1], [0, 1], 'k--', alpha=0.5)
plt.xlabel('False Positive Rate')
plt.ylabel('True Positive Rate')
plt.title('ROC Curve - Binary Flat Classification (6500 materials)')
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(out_dir / 'roc_curve_binary_flat.png', dpi=150)
plt.close()

# Confusion matrix
y_pred = cross_val_predict(best_pipe, X, y_binary, cv=cv, n_jobs=-1)
cm = confusion_matrix(y_binary, y_pred)

plt.figure(figsize=(5, 4))
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
            xticklabels=['Non-flat', 'Flat'],
            yticklabels=['Non-flat', 'Flat'])
plt.title('Confusion Matrix - RandomForest')
plt.ylabel('True')
plt.xlabel('Predicted')
plt.tight_layout()
plt.savefig(out_dir / 'confusion_matrix_binary_flat.png', dpi=150)
plt.close()

# ============================================================
# REGRESSION: flatness_score
# ============================================================
print("\n" + "="*60)
print("REGRESSION: flatness_score")
print("="*60)

cv_reg = KFold(n_splits=5, shuffle=True, random_state=42)

reg_models = {
    'LinearRegression': Pipeline([
        ('scaler', StandardScaler()),
        ('reg', LinearRegression())
    ]),
    'RandomForest': Pipeline([
        ('scaler', StandardScaler()),
        ('reg', RandomForestRegressor(n_estimators=300, random_state=42, n_jobs=-1))
    ]),
    'Ridge': Pipeline([
        ('scaler', StandardScaler()),
        ('reg', Ridge(alpha=1.0, random_state=42))
    ]),
}

for name, pipe in reg_models.items():
    scores_r2 = cross_val_score(pipe, X, y_cont, cv=cv_reg, scoring='r2', n_jobs=-1)
    scores_mae = cross_val_score(pipe, X, y_cont, cv=cv_reg, scoring='neg_mean_absolute_error', n_jobs=-1)
    scores_mse = cross_val_score(pipe, X, y_cont, cv=cv_reg, scoring='neg_mean_squared_error', n_jobs=-1)
    print(f"  {name}: R² = {scores_r2.mean():.4f} ± {scores_r2.std():.4f}, "
          f"MAE = {-scores_mae.mean():.4f}, MSE = {-scores_mse.mean():.4f}")
    
    if name == 'RandomForest':
        pipe.fit(X, y_cont)
        importances = pipe.named_steps['reg'].feature_importances_
        for feat, imp in sorted(zip(X.columns, importances), key=lambda x: -x[1])[:15]:
            print(f"    {feat:30s}: {imp:.4f}")

# Feature selection analysis
print("\n" + "="*60)
print("FEATURE SELECTION: Top features by ANOVA F-test")
print("="*60)

# For classification
selector = SelectKBest(f_classif, k='all')
selector.fit(X, y_binary)
scores = selector.scores_
for feat, score in sorted(zip(X.columns, scores), key=lambda x: -x[1])[:15]:
    print(f"  {feat:30s}: F = {score:.2f}")

# Save summary
summary = {
    'n_materials': len(df),
    'n_features': len(X.columns),
    'binary_flat_dist': df['binary_flat'].value_counts().to_dict(),
    'classification_results': {
        name: {
            'roc_auc': float(cross_val_score(pipe, X, y_binary, cv=cv, scoring='roc_auc', n_jobs=-1).mean()),
            'accuracy': float(cross_val_score(pipe, X, y_binary, cv=cv, scoring='accuracy', n_jobs=-1).mean()),
        } for name, pipe in results.items()
    },
    'regression_results': {
        name: {
            'r2': float(cross_val_score(pipe, X, y_cont, cv=cv_reg, scoring='r2', n_jobs=-1).mean()),
            'mae': float(-cross_val_score(pipe, X, y_cont, cv=cv_reg, scoring='neg_mean_absolute_error', n_jobs=-1).mean()),
        } for name, pipe in reg_models.items()
    }
}

import json
with open(out_dir / 'summary.json', 'w') as f:
    json.dump(summary, f, indent=2)

print(f"\nResults saved to {out_dir}")
print("Done!")