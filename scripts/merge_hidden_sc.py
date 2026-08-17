"""
Merge hidden superconductors annotation into tda_6500 dataset.

Reads:
  - data/tda_6500/merged_6500.csv
  - data/hidden_superconductors.csv

Writes:
  - data/stable/tda_6500_materials_with_hidden_sc.csv

Logic:
  - Matches hidden superconductors by exact formula first, then by partial
    case-insensitive string containment on the formula column.
  - Adds `hidden_sc_candidate` (0 by default, 1 on match) and `hidden_sc_note`
    without changing existing column order.
"""

import pandas as pd
from pathlib import Path


def merge_hidden_sc(
    merged_path: str = "data/tda_6500/merged_6500.csv",
    hidden_path: str = "data/hidden_superconductors.csv",
    out_path: str = "data/stable/tda_6500_materials_with_hidden_sc.csv",
) -> None:
    base = Path(__file__).resolve().parent.parent

    df = pd.read_csv(base / merged_path)
    hidden = pd.read_csv(base / hidden_path)

    if "formula" not in df.columns:
        raise KeyError("Column 'formula' not found in merged_6500.csv")

    df["formula_norm"] = df["formula"].astype(str).str.strip().str.lower()
    hidden["label_norm"] = hidden["material_label"].astype(str).str.strip().str.lower()

    df["hidden_sc_candidate"] = 0
    df["hidden_sc_note"] = ""

    for _, row in hidden.iterrows():
        label_norm = row["label_norm"]
        mask = df["formula_norm"] == label_norm
        if mask.any():
            df.loc[mask, "hidden_sc_candidate"] = 1
            df.loc[mask, "hidden_sc_note"] = row["note"]
        else:
            mask = df["formula_norm"].str.contains(label_norm, na=False)
            if mask.any():
                df.loc[mask, "hidden_sc_candidate"] = 1
                df.loc[mask, "hidden_sc_note"] = row["note"]

    df = df.drop(columns=["formula_norm"])
    df = df[
        [c for c in df.columns if c not in ("hidden_sc_candidate", "hidden_sc_note")]
        + ["hidden_sc_candidate", "hidden_sc_note"]
    ]

    out_file = base / out_path
    out_file.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_file, index=False)
    print(f"Saved {out_file} ({len(df)} rows, {len(df.columns)} columns)")


if __name__ == "__main__":
    merge_hidden_sc()
