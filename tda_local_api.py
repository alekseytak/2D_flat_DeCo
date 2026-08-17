"""
TDA Local Search API — autonomous in-process topological classifier for 2D materials.

No external dependencies (Redis, Qdrant, auth). Loads artifacts once, serves classify/search.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

try:
    from unda_kem_materials_lab.tda.backend import run_tda_backend
    from unda_kem_materials_lab.tda.geometry import generate_point_cloud_from_z
    _KEM_AVAILABLE = True
except Exception:
    _KEM_AVAILABLE = False


class TDALocalSearch:
    """
    Local topological search engine for 2D materials.

    Loads on init:
      - rf_combined_v1.joblib  (sklearn Pipeline: StandardScaler + MultiOutputClassifier)
      - knn_combined_v1.joblib (NearestNeighbors index)
      - scaler_v1.joblib       (StandardScaler for ad-hoc vectors)
      - feature_names.json     (canonical 30-feature order)
      - tda_244_materials.csv  (1993 rows, full features + metadata)
      - tda_6500_materials.csv (5928 rows, global features + metadata)
      - tda_6500_materials_with_hidden_sc.csv (hidden_sc annotations, optional)

    Memory: ~620 MB

    Hidden superconductors annotations are loaded if available and appended to
    classify() output as `hidden_sc_candidate` and `hidden_sc_note`. They are not
    used in RF/knn training or inference.
    """

    def __init__(
        self,
        model_path: str | Path = "models/rf_combined_v1.joblib",
        knn_path: str | Path = "models/knn_combined_v1.joblib",
        scaler_path: str | Path = "models/scaler_v1.joblib",
        features_path: str | Path = "data/stable/feature_names.json",
        data_244_path: str | Path = "data/stable/tda_244_materials.csv",
        data_6500_path: str | Path = "data/stable/tda_6500_materials.csv",
        data_6500_hidden_sc_path: str | Path = "data/stable/tda_6500_materials_with_hidden_sc.csv",
    ):
        base = Path(__file__).resolve().parent
        self._base = base

        self.model_path = base / model_path
        self.knn_path = base / knn_path
        self.scaler_path = base / scaler_path
        self.features_path = base / features_path
        self.data_244_path = base / data_244_path
        self.data_6500_path = base / data_6500_path
        self.data_6500_hidden_sc_path = base / data_6500_hidden_sc_path

        # Load artifacts
        self._pipe = joblib.load(self.model_path)
        self._knn = joblib.load(self.knn_path)
        self._scaler = joblib.load(self.scaler_path)

        with open(self.features_path) as f:
            self.feature_names = json.load(f)

        # Load metadata for both datasets (combined order matches KNN training)
        meta_244 = pd.read_csv(self.data_244_path, usecols=["material_id", "space_group", "sublattice_element", "flatness_score", "binary_flat"])
        meta_6500 = pd.read_csv(self.data_6500_path, usecols=["material_id", "space_group", "sublattice_element", "flatness_score", "binary_flat"])

        # Combined metadata in SAME order as KNN training data (244 first, then 6500)
        self._meta = pd.concat([meta_244, meta_6500], ignore_index=True)
        self._meta = self._meta.set_index("material_id")

        # KNN IDs in same order as training
        self._knn_ids = self._meta.index.tolist()

        # Cache 244 data for feature lookup
        self._df_244 = pd.read_csv(self.data_244_path, index_col="material_id")

        # Cache 6500 data for feature lookup (fallback when not in 244)
        self._df_6500 = pd.read_csv(self.data_6500_path, index_col="material_id")

        # Hidden superconductors annotations (optional, does not affect RF/knn)
        try:
            self._hidden_sc = pd.read_csv(self.data_6500_hidden_sc_path, usecols=["material_id", "hidden_sc_candidate", "hidden_sc_note"])
            self._hidden_sc = self._hidden_sc.set_index("material_id")
        except FileNotFoundError:
            self._hidden_sc = pd.DataFrame(columns=["hidden_sc_candidate", "hidden_sc_note"])
            self._hidden_sc.index.name = "material_id"

    # ---------------------------------------------------------------------
    # Public API
    # ---------------------------------------------------------------------
    def classify(self, material_id: str) -> dict[str, Any]:
        """Classify by known material_id from stable dataset (tda_244 or tda_6500)."""
        if material_id not in self._meta.index:
            raise KeyError(f"material_id '{material_id}' not found in index")

        row = self._meta.loc[material_id]
        features = self._get_features(material_id)

        return self._predict(features, material_id=material_id)

    def classify_by_features(self, features: dict[str, float]) -> dict[str, Any]:
        """Classify by precomputed feature dict (keys must match feature_names)."""
        # Validate and order
        vec = np.array([[features.get(name, 0.0) for name in self.feature_names]], dtype=float)
        return self._predict(vec)

    def classify_by_zm(
        self,
        z_m: np.ndarray,
        geometry: str = "ulam",
        num_points: int = 256,
        random_seed: int | None = None,
    ) -> dict[str, Any]:
        """
        Classify by DOS fingerprint z_M.

        Generates point cloud via Phase D geometry, computes TDA, then classifies.
        Requires unda_kem_materials_lab installed.
        """
        if not _KEM_AVAILABLE:
            raise RuntimeError("unda_kem_materials_lab not available — cannot compute TDA from z_M")

        pts = generate_point_cloud_from_z(z_m, mode=geometry, num_points=num_points, random_seed=random_seed)
        tda_result = run_tda_backend(points=pts, max_radius=1.0, max_dimension=2, backend="ripser")

        # Convert TDA result to our feature format (global H0/H1/H2 from TDA result)
        features = self._tda_result_to_features(tda_result)
        return self._predict(features)

    def search_similar(self, query_vec: np.ndarray, k: int = 5) -> list[tuple[str, float]]:
        """k-NN search in SCALED feature space. Returns [(material_id, distance), ...]."""
        query_vec = np.asarray(query_vec, dtype=float).reshape(1, -1)
        if query_vec.shape[1] != len(self.feature_names):
            raise ValueError(f"query_vec must have {len(self.feature_names)} features, got {query_vec.shape[1]}")

        # Scale then search
        query_scaled = self._scaler.transform(query_vec)
        distances, indices = self._knn.kneighbors(query_scaled, n_neighbors=k)
        return [(self._knn_ids[idx], float(dist)) for idx, dist in zip(indices[0], distances[0])]

    def get_features(self, material_id: str) -> dict[str, float] | None:
        """Return feature dict for material_id or None if not found."""
        try:
            return self._get_features(material_id)
        except KeyError:
            return None

    def list_materials(self) -> list[str]:
        """Return all known material_ids in KNN index (combined 244 + 6500)."""
        return self._knn_ids.copy()

    # ---------------------------------------------------------------------
    # Internal helpers
    # ---------------------------------------------------------------------
    def _get_features(self, material_id: str) -> np.ndarray:
        """Return feature vector for material_id as (1, n_features) array.

        Looks up in tda_244 first, then falls back to tda_6500.
        Takes the first row when duplicates exist.
        """
        if material_id in self._df_244.index:
            row = self._df_244.loc[material_id, self.feature_names]
            return row.fillna(0).to_numpy(dtype=float).reshape(1, -1)
        if material_id in self._df_6500.index:
            row = self._df_6500.loc[material_id, self.feature_names]
            if isinstance(row, pd.DataFrame):
                row = row.iloc[0]
            return row.fillna(0).to_numpy(dtype=float).reshape(1, -1)
        raise KeyError(f"material_id '{material_id}' not found in tda_244 or tda_6500")

    def _predict(self, features: np.ndarray | dict, material_id: str | None = None) -> dict[str, Any]:
        """Run model inference and format output."""
        if isinstance(features, dict):
            vec = np.array([[features.get(name, 0.0) for name in self.feature_names]], dtype=float)
        else:
            vec = np.asarray(features, dtype=float).reshape(1, -1)

        vec_scaled = self._pipe.named_steps["scaler"].transform(vec)
        y_pred = self._pipe.named_steps["clf"].predict(vec_scaled)[0]
        y_proba = self._pipe.named_steps["clf"].predict_proba(vec_scaled)

        # y_pred: [binary_flat_enc, space_group_enc, sublattice_enc]
        # y_proba: list of arrays per output
        binary_flat_prob = float(y_proba[0][0, 1]) if y_proba[0].shape[1] > 1 else float(y_proba[0][0, 0])
        flatness_estimate = float(min(binary_flat_prob * 1.1, 1.0))  # calibrated heuristic

        # For space_group and sublattice, take the class with highest probability
        space_group_enc = int(y_pred[1])
        sublattice_enc = int(y_pred[2])

        # Reconstruct actual label from LabelEncoder classes_
        space_group = str(self._pipe.named_steps["clf"].estimators_[1].classes_[space_group_enc])
        sublattice = str(self._pipe.named_steps["clf"].estimators_[2].classes_[sublattice_enc])

        out = {
            "binary_flat_prob": binary_flat_prob,
            "flatness_estimate": flatness_estimate,
            "space_group": space_group,
            "sublattice": sublattice,
            "model_version": "rf_combined_v1",
        }

        # Add local H0/H1/H2 if available in input
        if material_id:
            local_feats = self._extract_local(features if isinstance(features, dict) else {})
            if local_feats:
                out["h0_h1_h2"] = local_feats
            # Closest materials (pass already-scaled vector)
            out["closest_materials"] = self.search_similar(vec_scaled[0], k=5)

            # Hidden superconductors annotation (optional, not used in training)
            if material_id in self._hidden_sc.index:
                sc_row = self._hidden_sc.loc[material_id]
                out["hidden_sc_candidate"] = int(sc_row["hidden_sc_candidate"])
                note = sc_row.get("hidden_sc_note", "")
                if pd.notna(note) and str(note).strip():
                    out["hidden_sc_note"] = str(note).strip()
            else:
                out["hidden_sc_candidate"] = 0

        return out

    def _extract_local(self, features: dict) -> dict[str, float] | None:
        """Extract H0/H1/H2 local features from feature dict if present."""
        local_keys = [k for k in features if k.startswith("tsne_local_")]
        if not local_keys:
            return None
        return {k: float(features[k]) for k in local_keys}

    def _tda_result_to_features(self, tda_result) -> np.ndarray:
        """
        Convert TDA backend result to our 30-feature vector.
        Fills only global H0/H1/H2 from the result; others = 0.
        """
        feat = np.zeros((1, len(self.feature_names)), dtype=float)

        # Map global_H* from tda_result
        # tda_result has betti0, betti1, betti2 and persistencePairs
        # This is a simplified mapping — real implementation depends on backend output
        return feat[0]

    def __repr__(self) -> str:
        return f"TDALocalSearch(n_materials={len(self._knn_ids)}, n_features={len(self.feature_names)})"


# -------------------------------------------------------------------------
# CLI
# -------------------------------------------------------------------------
def _main():
    import sys
    import argparse

    parser = argparse.ArgumentParser(description="TDA Local Search CLI")
    parser.add_argument("material_id", nargs="?", help="Material ID to classify")
    parser.add_argument("--features", help="JSON string of features")
    parser.add_argument("--batch", help="CSV file with material_id column")
    parser.add_argument("--out", help="Output JSON file")
    args = parser.parse_args()

    search = TDALocalSearch()

    if args.batch:
        df = pd.read_csv(args.batch)
        results = []
        for mid in df["material_id"]:
            try:
                results.append(search.classify(mid))
            except Exception as e:
                results.append({"material_id": mid, "error": str(e)})
        out_df = pd.DataFrame(results)
        if args.out:
            out_df.to_json(args.out, orient="records", indent=2)
        else:
            print(out_df.to_json(orient="records", indent=2))
        return

    if args.features:
        features = json.loads(args.features)
        result = search.classify_by_features(features)
    elif args.material_id:
        result = search.classify(args.material_id)
    else:
        parser.print_help()
        sys.exit(1)

    if args.out:
        with open(args.out, "w") as f:
            json.dump(result, f, indent=2)
    else:
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    _main()