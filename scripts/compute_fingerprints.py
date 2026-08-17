import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def parse_z_m_parsed(z_m_parsed_str: str) -> np.ndarray | None:
    try:
        parsed = json.loads(z_m_parsed_str)
        return np.asarray(parsed, dtype=float)
    except Exception:
        return None


def compute_fingerprints_from_tda(
    df: pd.DataFrame,
    feature_names: list[str],
) -> pd.DataFrame:
    tda_feature_cols = [
        c for c in df.columns
        if c.startswith("global_H")
        or c.startswith("tsne_local_H")
        or c.startswith("simple_H")
        or c.startswith("montecarlo_H")
        or c.startswith("ulam_H")
    ]
    df = df.copy()
    df["z_M"] = df[tda_feature_cols].apply(
        lambda row: json.dumps(row.fillna(0).tolist()), axis=1
    )
    return df


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute z_M fingerprints for materials missing them."
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Path to tda_6500_materials.csv (without z_M column).",
    )
    parser.add_argument(
        "--hidden-sc",
        required=True,
        help="Path to tda_6500_materials_with_hidden_sc.csv (has z_M_parsed).",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Output CSV path with z_M column added.",
    )
    parser.add_argument(
        "--feature-names",
        required=True,
        help="Path to feature_names.json (canonical 30 TDA features).",
    )
    parser.add_argument(
        "--fallback",
        action="store_true",
        default=True,
        help="Compute z_M from TDA features when z_M_parsed is unavailable.",
    )
    args = parser.parse_args()

    base = Path(__file__).resolve().parent.parent
    input_path = base / args.input
    hidden_sc_path = base / args.hidden_sc
    output_path = base / args.output
    feature_names_path = base / args.feature_names

    df = pd.read_csv(input_path)
    hidden_sc = pd.read_csv(hidden_sc_path)
    feature_names = json.loads(feature_names_path.read_text())

    print(f"Input materials: {len(df)}")
    print(f"Hidden SC materials: {len(hidden_sc)}")

    has_z_m = "z_M" in df.columns
    has_z_m_parsed = "z_M_parsed" in hidden_sc.columns

    if has_z_m and df["z_M"].notna().all():
        print("All materials already have z_M. Nothing to do.")
        return

    hidden_sc_indexed = hidden_sc.set_index("material_id")

    z_m_values: list[np.ndarray | None] = []
    computed_count = 0
    parsed_count = 0
    fallback_count = 0

    for _, row in df.iterrows():
        mid = row["material_id"]
        z_m_val: np.ndarray | None = None

        if has_z_m and pd.notna(row.get("z_M")):
            try:
                z_m_val = np.asarray(json.loads(row["z_M"]), dtype=float)
            except Exception:
                z_m_val = None

        if z_m_val is None and has_z_m_parsed and mid in hidden_sc_indexed.index:
            parsed = parse_z_m_parsed(hidden_sc_indexed.loc[mid, "z_M_parsed"])
            if parsed is not None:
                z_m_val = parsed
                parsed_count += 1

        if z_m_val is None and args.fallback:
            tda_features = [
                c for c in df.columns
                if c.startswith("global_H")
                or c.startswith("tsne_local_H")
                or c.startswith("simple_H")
                or c.startswith("montecarlo_H")
                or c.startswith("ulam_H")
            ]
            if tda_features:
                vals = row[tda_features].fillna(0).values.astype(float)
                z_m_val = vals
                fallback_count += 1

        z_m_values.append(z_m_val)

    df["z_M"] = [
        json.dumps(v.tolist()) if v is not None else None
        for v in z_m_values
    ]

    print(f"Parsed from hidden_sc: {parsed_count}")
    print(f"Fallback from TDA features: {fallback_count}")
    print(f"Total with z_M: {df['z_M'].notna().sum()}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"Written {len(df)} rows to {output_path}")


if __name__ == "__main__":
    main()