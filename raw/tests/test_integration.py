"""
Integration tests for TDA API
"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
import numpy as np

from tda_api.main import app
from tda_api.services.model_service import ModelService, _model_service
from tda_api.core.config import Settings


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture(autouse=True)
def mock_model_service():
    """Create a mock model service with test data"""
    # Reset singleton
    import tda_api.services.model_service as ms
    ms._model_service = None
    
    with patch("tda_api.main.get_model_service") as mock_get:
        with patch("tda_api.services.model_service.get_model_service") as mock_get2:
            service = MagicMock(spec=ModelService)
            service.is_loaded = True
            service.settings = Settings()
            service.feature_names = [
                "tsne_local_H0_num", "tsne_local_H0_max_pers", "tsne_local_H0_mean_pers",
                "tsne_local_H1_num", "tsne_local_H1_max_pers", "tsne_local_H1_mean_pers",
                "tsne_local_H2_num", "tsne_local_H2_max_pers", "tsne_local_H2_mean_pers",
                "montecarlo_H1_max_persistence", "montecarlo_H1_num_intervals", "montecarlo_H1_sum_persistence",
                "ulam_H1_max_persistence", "ulam_H1_num_intervals", "ulam_H1_sum_persistence",
                "simple_H1_max_persistence", "simple_H1_num_intervals", "simple_H1_sum_persistence",
            ]
            
            import pandas as pd
            service.data_df = pd.DataFrame({
                "material_id": ["2dm-1001", "2dm-1002"],
                "formula": ["CePb5", "EuN2"],
                "space_group": [47, 38],
                "sublattice_element": ["Ce", "Eu"],
                "flatness_score": [0.93, 0.84],
                **{f: [0.1, 0.2] for f in service.feature_names}
            })
            
            # Mock methods
            service._get_features = MagicMock(return_value={f: 0.1 for f in service.feature_names})
            service._prepare_features = MagicMock(return_value=np.zeros((1, 18)))
            
            service.model = MagicMock()
            service.model.predict_proba = MagicMock(return_value=np.array([[0.3, 0.7]]))
            service.model.classes_ = np.array(["221", "164", "194", "225", "227", "166", "167", "14", "15", "38"])
            
            service.scaler = MagicMock()
            service.scaler.transform = MagicMock(return_value=np.zeros((1, 18)))
            
            service.knn_index = MagicMock()
            service.knn_index.kneighbors = MagicMock(return_value=(
                np.array([[0.1, 0.2]]), np.array([[0, 1]])
            ))
            
            async def mock_classify(material_id, tasks, include_features, include_h2_kpi):
                return {
                    "material_id": material_id,
                    "flat": {"probability": 0.87, "label": "flat", "flatness_estimate": 0.92, "confidence": "high"},
                    "space_group": {"predicted": "221", "top_k": [{"label": "221", "probability": 0.34}, {"label": "164", "probability": 0.18}], "confidence": "medium"},
                    "sublattice": {"predicted": "Te", "top_k": [{"label": "Te", "probability": 0.28}, {"label": "Se", "probability": 0.22}], "confidence": "low"},
                    "h2_complexity": {"montecarlo": {"sum_pers": 0.05, "num_intervals": 10, "H2CI": -0.1}, "ulam": {"sum_pers": 0.12, "num_intervals": 20, "H2CI": 0.8}, "simple": {"sum_pers": 0.0, "num_intervals": 0, "H2CI": -1.2}, "composite": 0.2, "category": "Moderate"},
                    "features": {f: 0.1 for f in service.feature_names} if include_features else None,
                }
            
            service.classify_material = mock_classify
            
            service.search_similar = MagicMock(return_value=[
                {"material_id": "2dm-1001", "distance": 0.1, "similarity": 0.91, "formula": "CePb5", "space_group": 47, "flatness_score": 0.93, "shared_features": ["H1 topology"]},
                {"material_id": "2dm-1002", "distance": 0.2, "similarity": 0.83, "formula": "EuN2", "space_group": 38, "flatness_score": 0.84, "shared_features": ["H1 topology"]},
            ])
            
            service.get_model_info = MagicMock(return_value={
                "model_version": "rf_combined_v1",
                "training_date": "2026-07-17",
                "n_training_samples": 1993,
                "feature_sets": {"local": service.feature_names[:9], "global": service.feature_names[9:]},
                "performance": {"space_group_top10": {"accuracy": 0.47, "std": 0.038, "n_classes": 10}},
                "top_features": {"space_group": ["tsne_local_H0_mean_pers (11.5%)"]},
                "h2_complexity_kpi": {"available": True},
            })
            
            service.get_features = MagicMock(return_value={
                "material_id": "2dm-1001",
                "tda_features": {
                    "global": {f: 0.1 for f in service.feature_names[9:]},
                    "local_tsne": {f: 0.1 for f in service.feature_names[:9]},
                },
                "metadata": {"formula": "CePb5", "space_group": 47, "sublattice_element": "Ce", "flatness_score": 0.93},
                "embeddings": {"tsne_3d": {"x": 0, "y": 0, "z": 0}},
            })
            
            mock_get.return_value = service
            mock_get2.return_value = service
            yield service


class TestHealthEndpoint:
    def test_health_check(self, client, mock_model_service):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["model_loaded"] is True

    def test_metrics_endpoint(self, client):
        response = client.get("/metrics")
        assert response.status_code == 200
        assert "text/plain" in response.headers["content-type"]


class TestClassifyEndpoint:
    def test_classify_single_material(self, client, mock_model_service):
        response = client.post(
            "/api/v1/classify",
            json={
                "material_ids": ["2dm-1001"],
                "tasks": ["flat", "space_group", "sublattice"],
                "include_features": False,
                "include_h2_kpi": True,
            },
            headers={"Authorization": "Bearer test-key"}
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        pred = data[0]
        assert pred["material_id"] == "2dm-1001"
        assert "flat" in pred
        assert "space_group" in pred
        assert "sublattice" in pred
        assert "h2_complexity" in pred

    def test_classify_multiple_materials(self, client, mock_model_service):
        response = client.post(
            "/api/v1/classify",
            json={
                "material_ids": ["2dm-1001", "2dm-1002"],
                "tasks": ["flat"],
                "include_features": True,
            },
            headers={"Authorization": "Bearer test-key"}
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2

    def test_classify_empty_material_ids_fails(self, client, mock_model_service):
        response = client.post(
            "/api/v1/classify",
            json={"material_ids": [], "tasks": ["flat"]},
            headers={"Authorization": "Bearer test-key"}
        )
        assert response.status_code == 422

    def test_classify_too_many_materials_fails(self, client, mock_model_service):
        response = client.post(
            "/api/v1/classify",
            json={"material_ids": [f"2dm-{i}" for i in range(101)], "tasks": ["flat"]},
            headers={"Authorization": "Bearer test-key"}
        )
        assert response.status_code == 422

    def test_classify_requires_auth(self, client):
        response = client.post(
            "/api/v1/classify",
            json={"material_ids": ["2dm-1001"], "tasks": ["flat"]}
        )
        assert response.status_code == 401


class TestBatchClassifyEndpoint:
    def test_batch_classify(self, client, mock_model_service):
        response = client.post(
            "/api/v1/classify/batch",
            json={
                "material_ids": ["2dm-1001", "2dm-1002"],
                "tasks": ["flat"],
            },
            headers={"Authorization": "Bearer test-key"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "batch_id" in data
        assert data["status"] == "accepted"


class TestSimilaritySearch:
    def test_search_by_material_id(self, client, mock_model_service):
        response = client.post(
            "/api/v1/search/similar",
            json={
                "query": {"type": "material_id", "value": "2dm-1001"},
                "k": 5,
                "feature_space": "combined",
            },
            headers={"Authorization": "Bearer test-key"}
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["results"]) <= 5
        assert data["feature_space"] == "combined"

    def test_search_by_feature_vector(self, client, mock_model_service):
        feature_vector = {f: 0.1 for f in mock_model_service.feature_names}
        response = client.post(
            "/api/v1/search/similar",
            json={
                "query": {"type": "feature_vector", "value": feature_vector},
                "k": 3,
                "feature_space": "global",
            },
            headers={"Authorization": "Bearer test-key"}
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["results"]) <= 3

    def test_search_invalid_k_fails(self, client, mock_model_service):
        response = client.post(
            "/api/v1/search/similar",
            json={
                "query": {"type": "material_id", "value": "2dm-1001"},
                "k": 0,
            },
            headers={"Authorization": "Bearer test-key"}
        )
        assert response.status_code == 422


class TestFlatCandidateSearch:
    def test_search_flat_candidates(self, client, mock_model_service):
        response = client.post(
            "/api/v1/search/flat-candidates",
            json={
                "filters": {"flat_probability_min": 0.8, "elements": ["Te", "Se"]},
                "limit": 10,
                "sort_by": "flat_probability",
            },
            headers={"Authorization": "Bearer test-key"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "candidates" in data
        assert data["returned"] <= 10


class TestModelInfo:
    def test_model_info(self, client, mock_model_service):
        response = client.get("/api/v1/model/info", headers={"Authorization": "Bearer test-key"})
        assert response.status_code == 200
        data = response.json()
        assert "model_version" in data
        assert "performance" in data
        assert "top_features" in data


class TestFeaturesEndpoint:
    def test_get_features(self, client, mock_model_service):
        response = client.get("/api/v1/materials/2dm-1001/features", headers={"Authorization": "Bearer test-key"})
        assert response.status_code == 200
        data = response.json()
        assert data["material_id"] == "2dm-1001"
        assert "tda_features" in data


class TestRateLimiting:
    def test_rate_limit_headers_present(self, client, mock_model_service):
        response = client.get("/health")
        assert "X-RateLimit-Limit" in response.headers
        assert "X-RateLimit-Remaining" in response.headers


class TestCORS:
    def test_cors_headers(self, client):
        response = client.options("/health", headers={"Origin": "http://localhost:3000"})
        assert response.headers.get("access-control-allow-origin") == "*"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])