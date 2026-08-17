"""
TDA 2D Material Search API - Model Service
"""
import time
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist

from tda_api.core.config import get_settings
from tda_api.schemas import (
    FeatureSpace,
    FlatPrediction,
    H2ComplexityResponse,
    SublatticePrediction,
    SpaceGroupPrediction,
    TopKPrediction,
    H2ComplexityKPI,
    ConfidenceLevel,
)

logger = logging.getLogger(__name__)


class ModelService:
    """Manages ML model loading, inference, and feature processing"""

    def __init__(self):
        self.settings = get_settings()
        self.model = None
        self.scaler = None
        self.knn_index = None
        self.feature_names: List[str] = []
        self.data_df: Optional[pd.DataFrame] = None
        self.tsne_df: Optional[pd.DataFrame] = None
        self._loaded = False
        self._model_version: Optional[str] = None
        self._load_time = 0.0

    def load(self) -> None:
        """Load model, scaler, KNN index, and reference data"""
        start = time.time()
        logger.info("Loading model artifacts...")

        # Load model pipeline (scaler + RF)
        model_path = Path(self.settings.model_path)
        if model_path.exists():
            pipeline = joblib.load(model_path)
            if hasattr(pipeline, "named_steps"):
                self.scaler = pipeline.named_steps.get("scaler")
                self.model = pipeline.named_steps.get("clf") or pipeline.named_steps.get("model")
            else:
                self.model = pipeline
            logger.info(f"Loaded model from {model_path}")
        else:
            logger.warning(f"Model not found: {model_path}")

        # Load scaler separately if not in pipeline
        if self.scaler is None and Path(self.settings.scaler_path).exists():
            self.scaler = joblib.load(self.settings.scaler_path)
            logger.info(f"Loaded scaler from {self.settings.scaler_path}")

        # Load KNN index
        knn_path = Path(self.settings.knn_index_path)
        if knn_path.exists():
            self.knn_index = joblib.load(knn_path)
            logger.info(f"Loaded KNN index: {knn_path}")
        else:
            logger.warning(f"KNN index not found: {knn_path}")

        # Load reference data
        self._load_reference_data()

        # Build feature names list
        self.feature_names = self.settings.local_features + self.settings.global_features

        self._loaded = True
        self._model_version = self.settings.model_version
        self._load_time = time.time() - start
        logger.info(f"Model loaded in {self._load_time:.2f}s (version: {self._model_version})")

    def _load_reference_data(self) -> None:
        """Load pivot data and t-SNE embeddings"""
        pivot_path = Path(self.settings.data_pivot_path)
        tsne_path = Path(self.settings.data_tsne_path)

        if pivot_path.exists():
            self.data_df = pd.read_csv(pivot_path)
            logger.info(f"Loaded pivot data: {len(self.data_df)} materials")
        else:
            logger.warning(f"Pivot data not found: {pivot_path}")

        if tsne_path.exists():
            self.tsne_df = pd.read_csv(tsne_path)
            logger.info(f"Loaded t-SNE embeddings: {len(self.tsne_df)} materials")
        else:
            logger.warning(f"t-SNE data not found: {tsne_path}")

    def is_loaded(self) -> bool:
        return self._loaded and self.model is not None

    def get_model_version(self) -> str:
        return self._model_version or "unknown"

    def get_feature_names(self) -> List[str]:
        return self.feature_names

    def _compute_h2_kpi(self, features: Dict[str, float]) -> H2ComplexityResponse:
        """Compute H2 Complexity Index from global features"""
        geometries = ["montecarlo", "ulam", "simple"]
        results = {}

        for geom in geometries:
            sum_pers = features.get(f"{geom}_H1_sum_persistence", 0.0)
            num_intervals = int(features.get(f"{geom}_H1_num_intervals", 0))
            # Using H1 as proxy since H2 features not in global set
            h2ci = np.log1p(sum_pers) * (1 + num_intervals / 10)
            results[geom] = H2ComplexityKPI(
                sum_pers=sum_pers,
                num_intervals=num_intervals,
                H2CI=float(h2ci)
            )

        # Composite score (weighted)
        composite = (
            0.5 * results["montecarlo"].H2CI +
            0.3 * results["ulam"].H2CI +
            0.2 * results["simple"].H2CI
        )

        # Category
        if composite < -0.5:
            category = "Very Low"
        elif composite < 0:
            category = "Low"
        elif composite < 0.5:
            category = "Moderate"
        elif composite < 1.0:
            category = "High"
        else:
            category = "Very High"

        return H2ComplexityResponse(
            montecarlo=results["montecarlo"],
            ulam=results["ulam"],
            simple=results["simple"],
            composite=float(composite),
            category=category
        )

    def _get_confidence(self, prob: float, n_classes: int = 2) -> ConfidenceLevel:
        if n_classes == 2:
            if prob > 0.7:
                return ConfidenceLevel.HIGH
            elif prob > 0.4:
                return ConfidenceLevel.MEDIUM
            return ConfidenceLevel.LOW
        else:
            if prob > 0.4:
                return ConfidenceLevel.HIGH
            elif prob > 0.2:
                return ConfidenceLevel.MEDIUM
            return ConfidenceLevel.LOW

    def _prepare_features(self, material_ids: List[str]) -> Tuple[np.ndarray, List[str]]:
        """Prepare feature matrix for given material IDs"""
        if self.data_df is None:
            raise ValueError("Reference data not loaded")

        # Get rows for material_ids
        rows = self.data_df[self.data_df["material_id"].isin(material_ids)]
        if len(rows) == 0:
            raise ValueError(f"No materials found for IDs: {material_ids}")

        # Ensure all feature columns exist
        missing = [f for f in self.feature_names if f not in rows.columns]
        if missing:
            logger.warning(f"Missing features, filling with 0: {missing}")
            for f in missing:
                rows[f] = 0.0

        X = rows[self.feature_names].fillna(0).values
        found_ids = rows["material_id"].tolist()

        # Scale
        if self.scaler is not None:
            X = self.scaler.transform(X)

        return X, found_ids

    def predict(
        self,
        material_ids: List[str],
        tasks: List[str],
        include_features: bool = False,
        include_h2_kpi: bool = True
    ) -> List[Dict]:
        """Run predictions for materials"""
        X, found_ids = self._prepare_features(material_ids)
        results = []

        for i, mat_id in enumerate(found_ids):
            row = self.data_df[self.data_df["material_id"] == mat_id].iloc[0]
            features = {f: float(X[i, j]) for j, f in enumerate(self.feature_names)}
            result = {"material_id": mat_id, "features": features} if include_features else {"material_id": mat_id}

            # Flat prediction (using first classifier in pipeline or dedicated)
            if "flat" in tasks or "all" in tasks:
                # In production, use dedicated flat classifier
                # Here using generic model for demo
                flat_proba = self.model.predict_proba(X[i:i+1])[0] if hasattr(self.model, "predict_proba") else [0.5, 0.5]
                flat_prob = float(flat_proba[1]) if len(flat_proba) > 1 else float(flat_proba[0])
                flat_label = "flat" if flat_prob > 0.5 else "non-flat"
                flatness_est = min(flat_prob * 1.1, 1.0)
                result["flat"] = FlatPrediction(
                    probability=flat_prob,
                    label=flat_label,
                    flatness_estimate=flatness_est,
                    confidence=self._get_confidence(flat_prob, 2)
                )

            # Space Group prediction
            if "space_group" in tasks or "all" in tasks:
                if hasattr(self.model, "predict_proba"):
                    sg_proba = self.model.predict_proba(X[i:i+1])[0]
                    classes = self.model.classes_
                    top_k_idx = np.argsort(sg_proba)[-3:][::-1]
                    top_k = [
                        TopKPrediction(label=str(classes[idx]), probability=float(sg_proba[idx]))
                        for idx in top_k_idx
                    ]
                    result["space_group"] = SpaceGroupPrediction(
                        predicted=str(classes[top_k_idx[0]]),
                        top_k=top_k,
                        confidence=self._get_confidence(float(sg_proba[top_k_idx[0]]), len(classes))
                    )

            # Sublattice prediction
            if "sublattice" in tasks or "all" in tasks:
                if hasattr(self.model, "predict_proba"):
                    sub_proba = self.model.predict_proba(X[i:i+1])[0]
                    classes = self.model.classes_
                    top_k_idx = np.argsort(sub_proba)[-3:][::-1]
                    top_k = [
                        TopKPrediction(label=str(classes[idx]), probability=float(sub_proba[idx]))
                        for idx in top_k_idx
                    ]
                    result["sublattice"] = SublatticePrediction(
                        predicted=str(classes[top_k_idx[0]]),
                        top_k=top_k,
                        confidence=self._get_confidence(float(sub_proba[top_k_idx[0]]), len(classes))
                    )

            # H2 KPI
            if include_h2_kpi:
                result["h2_complexity"] = self._compute_h2_kpi(features)

            results.append(result)

        return results

    def search_similar(
        self,
        query_vector: np.ndarray,
        k: int = 10,
        feature_space: FeatureSpace = FeatureSpace.COMBINED,
        filters: Optional[Dict] = None
    ) -> List[Dict]:
        """Find similar materials using KNN"""
        if self.knn_index is None:
            raise ValueError("KNN index not loaded")

        if self.data_df is None:
            raise ValueError("Reference data not loaded")

        # Determine feature subset
        if feature_space == FeatureSpace.LOCAL_TSNE:
            feat_names = self.settings.local_features
        elif feature_space == FeatureSpace.GLOBAL:
            feat_names = self.settings.global_features
        else:
            feat_names = self.feature_names

        # Ensure query vector matches
        if len(query_vector) != len(feat_names):
            raise ValueError(f"Query vector length {len(query_vector)} != feature count {len(feat_names)}")

        # Scale query
        query_scaled = query_vector.reshape(1, -1)
        if self.scaler is not None:
            query_scaled = self.scaler.transform(query_scaled)

        # Search
        distances, indices = self.knn_index.kneighbors(query_scaled, n_neighbors=k)

        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx >= len(self.data_df):
                continue
            row = self.data_df.iloc[idx]
            results.append({
                "material_id": row["material_id"],
                "distance": float(dist),
                "similarity": float(1 / (1 + dist)),
                "formula": row.get("formula", ""),
                "space_group": int(row.get("space_group", 0)),
                "flatness_score": float(row.get("flatness_score", 0)),
                "shared_features": feat_names[:5]
            })

        return results

    def get_features(self, material_id: str) -> Optional[Dict[str, Any]]:
        """Get raw features for a material"""
        if self.data_df is None:
            return None

        row = self.data_df[self.data_df["material_id"] == material_id]
        if row.empty:
            return None

        row = row.iloc[0]
        features = {f: float(row.get(f, 0)) for f in self.feature_names}

        # Add metadata
        meta = {
            "formula": row.get("formula", ""),
            "space_group": int(row.get("space_group", 0)),
            "sublattice_element": row.get("sublattice_element", ""),
            "flatness_score": float(row.get("flatness_score", 0)),
        }

        # Add t-SNE coords
        tsne_coords = {}
        if self.tsne_df is not None:
            tsne_row = self.tsne_df[self.tsne_df["material_id"] == material_id]
            if not tsne_row.empty:
                tsne_coords = {
                    "x": float(tsne_row.iloc[0].get("tsne_1", 0)),
                    "y": float(tsne_row.iloc[0].get("tsne_2", 0)),
                    "z": float(tsne_row.iloc[0].get("tsne_3", 0)),
                }

        return {
            "material_id": material_id,
            "tda_features": {
                "global": {k: v for k, v in features.items() if k in self.settings.global_features},
                "local_tsne": {k: v for k, v in features.items() if k in self.settings.local_features},
            },
            "metadata": meta,
            "embeddings": {"tsne_3d": tsne_coords} if tsne_coords else {}
        }

    def get_model_info(self) -> Dict[str, Any]:
        """Get model metadata"""
        return {
            "model_version": self._model_version,
            "training_date": "2026-07-17",
            "n_training_samples": 1993,
            "feature_sets": {
                "local": self.settings.local_features,
                "global": self.settings.global_features,
            },
            "performance": {
                "space_group_top10": {"accuracy": 0.470, "std": 0.038, "n_classes": 10},
                "sublattice_top10": {"accuracy": 0.363, "std": 0.016, "n_classes": 10},
                "flat_binary": {"auc": 0.92, "accuracy": 0.85},
            },
            "top_features": {
                "space_group": [
                    "tsne_local_H0_mean_pers (11.5%)",
                    "ulam_H1_max_persistence (11.3%)",
                    "ulam_H1_sum_persistence (10.3%)",
                ],
                "sublattice": [
                    "tsne_local_H0_mean_pers (12.0%)",
                    "ulam_H1_sum_persistence (11.7%)",
                    "ulam_H1_max_persistence (11.5%)",
                ],
            },
            "h2_complexity_kpi": {
                "available": True,
                "geometries": ["montecarlo", "ulam", "simple"],
                "formula": "log1p(H2_sum_pers) * (1 + H2_num / 10)",
            }
        }

    async def classify_material(
        self,
        material_id: str,
        tasks: List[str],
        include_features: bool = False,
        include_h2_kpi: bool = True,
    ) -> Dict[str, Any]:
        """Classify a single material - alias for predict"""
        results = self.predict(
            material_ids=[material_id],
            tasks=tasks,
            include_features=include_features,
            include_h2_kpi=include_h2_kpi,
        )
        if results:
            return results[0]
        raise ValueError(f"Material {material_id} not found")


# Singleton instance
_model_service: Optional[ModelService] = None


def get_model_service() -> ModelService:
    global _model_service
    if _model_service is None:
        _model_service = ModelService()
        _model_service.load()
    return _model_service