import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]


def test_canonical_feature_names_are_30_and_unique():
    names = json.loads((ROOT / "data/stable/feature_names.json").read_text())
    assert len(names) == 30
    assert len(set(names)) == 30


def test_hidden_sc_dataset_has_expected_schema_and_labels():
    df = pd.read_csv(ROOT / "data/stable/tda_6500_materials_with_hidden_sc.csv")
    required = {
        "material_id",
        "source_db",
        "s_flat_original",
        "flatness_score",
        "z_M_parsed",
        "hidden_sc_candidate",
        "hidden_sc_note",
    }
    assert required.issubset(df.columns)
    assert len(df) > 0
    assert set(df["hidden_sc_candidate"].dropna().unique()).issubset({0, 1})


def test_tda_pivot_contains_material_and_feature_columns():
    df = pd.read_csv(ROOT / "data/tda_6500/tda_6500_pivot.csv", nrows=1)
    required = {"material_id", "source_db", "s_flat", "flatness_score", "H0_count", "H1_count", "H2_count"}
    assert required.issubset(df.columns)
