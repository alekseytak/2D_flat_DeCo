"""
TDA 2D Material Search API - Feature Service
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Any

from tda_api.core.config import get_settings
from tda_api.schemas import FeatureSpace, DistanceMetric
from tda_api.services.model_service import ModelService, get_model_service


class FeatureService:
    """Handles feature retrieval, similarity search, and candidate filtering"""

    def __init__(self, model_service: ModelService):
        self.model = model_service
        self.settings = get_settings()
        self._data_loaded = False

    @property
    def index_ready(self) -> bool:
        return self.model.knn_index is not None

    def load_data(self) -> None:
        """Pre-load any additional data if needed"""
        self._data_loaded = True

    def search_similar(
        self,
        query: Dict[str, Any],
        k: int = 10,
        feature_space: FeatureSpace = FeatureSpace.COMBINED,
        distance_metric: DistanceMetric = DistanceMetric.EUCLIDEAN,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict]:
        """Find similar materials by query"""
        # Get query vector
        if query["type"] == "material_id":
            features = self.model._get_features(query["value"])
            if features is None:
                raise ValueError(f"Material {query['value']} not found")
            query_vector = np.array([features.get(f, 0) for f in self.model.feature_names])
        else:
            query_vector = np.array([query["value"].get(f, 0) for f in self.model.feature_names])

        return self.model.search_similar(
            query_vector=query_vector,
            k=k,
            feature_space=feature_space,
            filters=filters
        )

    def search_flat_candidates(
        self,
        filters: Dict[str, Any],
        limit: int = 50,
        sort_by: str = "flat_probability"
    ) -> List[Dict]:
        """Search for flat-band material candidates"""
        if self.model.data_df is None:
            return []

        df = self.model.data_df.copy()

        # Apply filters
        if filters.get("flat_probability_min"):
            df = df[df["flatness_score"] >= filters["flat_probability_min"]]
        if filters.get("flatness_estimate_min"):
            df = df[df["flatness_score"] >= filters["flatness_estimate_min"]]
        if filters.get("elements"):
            df = df[df["sublattice_element"].isin(filters["elements"])]
        if filters.get("space_groups"):
            df = df[df["space_group"].isin(filters["space_groups"])]
        if filters.get("exclude_known"):
            # Exclude materials already in training (simplified)
            pass

        # Sort
        if sort_by == "flat_probability":
            df = df.sort_values("flatness_score", ascending=False)
        elif sort_by == "h2_complexity":
            # Use proxy
            pass

        df = df.head(limit)

        candidates = []
        for _, row in df.iterrows():
            candidates.append({
                "material_id": row["material_id"],
                "formula": row.get("formula", ""),
                "flat_probability": float(row.get("flatness_score", 0)),
                "flatness_estimate": float(min(row.get("flatness_score", 0) * 1.1, 1.0)),
                "space_group": int(row.get("space_group", 0)),
                "sublattice_element": row.get("sublattice_element", ""),
                "h2_complexity": 0.0,  # Placeholder
                "tsne_coords": {"x": 0, "y": 0, "z": 0},
            })

        return candidates

    def get_features(self, material_id: str) -> Optional[Dict]:
        """Get features for a material"""
        return self.model.get_features(material_id)