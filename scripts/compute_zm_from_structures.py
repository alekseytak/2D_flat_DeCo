"""Compute z_M fingerprints for 2DMatPedia materials from crystal structures.

Reads the 2DMatPedia raw DB (JSONL), extracts crystal structures,
runs ripser persistence homology on atomic position point clouds,
computes TDA features, and derives z_M fingerprints.
"""
from __future__ import annotations

import csv
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from ripser import ripser


def extract_point_cloud_from_structure(structure: dict) -> np.ndarray | None:
    """Extract atomic positions as a point cloud from a pymatgen-style structure."""
    sites = structure.get("sites", [])
    if not sites:
        return None
    pts = []
    for site in sites:
        xyz = site.get("xyz")
        if xyz is not None and len(xyz) >= 3:
            pts.append([float(xyz[0]), float(xyz[1]), float(xyz[2])])
    if not pts:
        return None
    return np.array(pts, dtype=float)


def compute_tda_features(pts: np.ndarray, max_radius: float = 1.0, max_dim: int = 2) -> dict:
    """Compute basic TDA features from a point cloud using ripser."""
    result = ripser(pts, maxdim=max_dim, thresh=max_radius)
    dgms = result["dgms"]

    features: dict[str, float] = {}
    for dim in range(max_dim + 1):
        dgm = dgms[dim] if dim < len(dgms) and dgms[dim] is not None else np.zeros((0, 2), dtype=float)
        if len(dgm) == 0:
            features[f"global_H{dim}_count"] = 0
            features[f"global_H{dim}_max_pers"] = 0.0
            features[f"global_H{dim}_mean_pers"] = 0.0
            features[f"global_H{dim}_sum_pers"] = 0.0
            continue

        births = dgm[:, 0]
        deaths = dgm[:, 1]
        # Replace infinite deaths with max_radius
        finite_deaths = np.where(np.isfinite(deaths), deaths, max_radius)
        persistences = finite_deaths - births

        features[f"global_H{dim}_count"] = float(len(dgm))
        features[f"global_H{dim}_max_pers"] = float(np.max(persistences)) if len(persistences) > 0 else 0.0
        features[f"global_H{dim}_mean_pers"] = float(np.mean(persistences)) if len(persistences) > 0 else 0.0
        features[f"global_H{dim}_sum_pers"] = float(np.sum(persistences)) if len(persistences) > 0 else 0.0

    return features


def main() -> None:
    base = Path(__file__).resolve().parent.parent
    raw_db_path = base / "data" / "stable" / "2dmatpedia_raw_db.json"
    target_csv_path = base / "data" / "stable" / "tda_6500_materials_2dmatpedia_with_zm.csv"
    output_csv_path = base / "data" / "stable" / "tda_6500_materials_2dmatpedia_with_zm.csv"

    # Load target CSV
    df = pd.read_csv(target_csv_path)
    print(f"Total rows in target CSV: {len(df)}")

    # Find rows with null/empty z_M
    null_mask = df["z_M"].isna() | (df["z_M"].astype(str).str.strip() == "") | (df["z_M"].astype(str).str.strip() == "[]")
    null_ids = set(df.loc[null_mask, "material_id"])
    print(f"Materials with null z_M: {len(null_ids)}")

    if not null_ids:
        print("All materials already have z_M. Nothing to do.")
        return

    # Load raw DB
    records = []
    with open(raw_db_path) as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))

    # Build lookup by material_id
    db_by_id = {rec.get("material_id", ""): rec for rec in records}

    # Compute z_M for each null-zM material
    updated = 0
    failed = 0
    for material_id in sorted(null_ids):
        rec = db_by_id.get(material_id)
        if rec is None:
            print(f"  WARNING: {material_id} not found in raw DB, skipping")
            failed += 1
            continue

        structure = rec.get("structure", {})
        if not structure:
            print(f"  WARNING: {material_id} has no structure, skipping")
            failed += 1
            continue

        pts = extract_point_cloud_from_structure(structure)
        if pts is None or len(pts) < 2:
            print(f"  WARNING: {material_id} has too few points ({len(pts) if pts is not None else 0}), skipping")
            failed += 1
            continue

        try:
            tda_features = compute_tda_features(pts)
            # Build z_M as JSON array of all TDA feature values
            feature_cols = [
                "global_H0_count", "global_H0_max_pers", "global_H0_mean_pers", "global_H0_sum_pers",
                "global_H1_count", "global_H1_max_pers", "global_H1_mean_pers", "global_H1_sum_pers",
                "global_H2_count", "global_H2_max_pers", "global_H2_mean_pers", "global_H2_sum_pers",
            ]
            zm_values = [tda_features.get(c, 0.0) for c in feature_cols]
            zm_json = json.dumps(zm_values)

            df.loc[df["material_id"] == material_id, "z_M"] = zm_json
            updated += 1

            if updated % 50 == 0:
                print(f"  Progress: {updated}/{len(null_ids)} computed...")
        except Exception as exc:
            print(f"  ERROR computing z_M for {material_id}: {exc}")
            failed += 1

    print(f"\nDone: {updated} updated, {failed} failed, {len(null_ids) - updated - failed} unchanged")

    # Write output
    output_csv_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_csv_path, index=False)
    print(f"Written {len(df)} rows to {output_csv_path}")

    # Also update the stable tda_6500_materials.csv if any of these materials are in it
    # (they shouldn't be, since the 603 are 2DMatPedia-only)


if __name__ == "__main__":
    main()
