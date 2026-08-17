import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


def normalize_col(name: str) -> str:
    return name.lower().replace(" ", "_").replace("-", "_")


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest 2DMatpedia CSV data.")
    parser.add_argument("--input", required=True, help="Path to raw CSV file")
    parser.add_argument(
        "--output",
        default="data/stable/tda_6500_materials.csv",
        help="Output CSV path",
    )
    parser.add_argument(
        "--incremental",
        action="store_true",
        help="Only add new rows not already in output",
    )
    parser.add_argument(
        "--with-hidden-sc",
        action="store_true",
        help="Run merge_hidden_sc.py after ingestion",
    )
    args = parser.parse_args()

    base_dir = Path(__file__).resolve().parent.parent
    input_path = base_dir / args.input
    output_path = base_dir / args.output
    feature_names_path = base_dir / "data" / "stable" / "feature_names.json"
    manifest_path = base_dir / "data" / "stable" / "ingestion_manifest.json"

    feature_names = json.loads(feature_names_path.read_text())
    feature_lower = {normalize_col(f): f for f in feature_names}

    df = pd.read_csv(input_path)

    col_map = {}
    for col in df.columns:
        norm = normalize_col(col)
        if norm in feature_lower:
            col_map[col] = feature_lower[norm]
    # Map 2DMatPedia-specific columns
    if 'formula_pretty' in df.columns and 'formula' not in df.columns:
        col_map['formula_pretty'] = 'formula'
    df.rename(columns=col_map, inplace=True)

    if df["material_id"].duplicated().any():
        print("Error: duplicate material_id found", file=sys.stderr)
        sys.exit(1)

    if args.incremental and output_path.exists():
        existing = pd.read_csv(output_path)
        existing_ids = set(existing["material_id"])
        new_df = df[~df["material_id"].isin(existing_ids)]
    else:
        new_df = df

    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists():
        new_df.to_csv(output_path, mode="a", header=False, index=False)
    else:
        new_df.to_csv(output_path, index=False)

    source_hash = hashlib.sha256(input_path.read_bytes()).hexdigest()
    manifest = {
        "source_file": str(input_path),
        "source_hash": source_hash,
        "row_count": len(df),
        "date": datetime.now(timezone.utc).isoformat(),
        "incremental": args.incremental,
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")

    if args.with_hidden_sc:
        subprocess.run(
            [sys.executable, str(base_dir / "scripts" / "merge_hidden_sc.py")],
            check=True,
        )

    total = len(pd.read_csv(output_path))
    print(f"Ingestion complete: {len(new_df)} new rows added to {output_path}")
    print(f"Source: {input_path} (sha256: {source_hash})")
    print(f"Total rows in output: {total}")


if __name__ == "__main__":
    main()