"""
Unit tests for TDA API
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
import numpy as np
import pandas as pd

from tda_api.core.config import Settings, get_settings
from tda_api.schemas import (
    ClassifyRequest,
    SimilarityRequest,
    SimilarityQuery,
    FeatureSpace,
    DistanceMetric,
    TaskType,
    LocalTDAFeatures,
    GlobalTDAFeatures,
)


class TestConfig:
    def test_default_settings(self):
        settings = Settings()
        assert settings.app_name == "tda-2d-api"
        assert settings.port == 8080
        assert settings.rate_limit_classify == 100

    def test_custom_settings_from_env(self, monkeypatch):
        monkeypatch.setenv("PORT", "9000")
        monkeypatch.setenv("RATE_LIMIT_CLASSIFY", "200")
        settings = Settings()
        assert settings.port == 9000
        assert settings.rate_limit_classify == 200


class TestSchemas:
    def test_classify_request_valid(self):
        req = ClassifyRequest(
            material_ids=["2dm-1001", "2dm-1002"],
            tasks=[TaskType.FLAT, TaskType.SPACE_GROUP],
            include_features=True,
            include_h2_kpi=True,
        )
        assert len(req.material_ids) == 2
        assert TaskType.FLAT in req.tasks
        assert req.include_features is True

    def test_classify_request_empty_material_ids_fails(self):
        with pytest.raises(ValueError):
            ClassifyRequest(material_ids=[])

    def test_classify_request_too_many_material_ids_fails(self):
        with pytest.raises(ValueError):
            ClassifyRequest(material_ids=[f"2dm-{i}" for i in range(101)])

    def test_similarity_request_material_id(self):
        req = SimilarityRequest(
            query=SimilarityQuery(type="material_id", value="2dm-1001"),
            k=10,
            feature_space=FeatureSpace.COMBINED,
            distance_metric=DistanceMetric.EUCLIDEAN,
        )
        assert req.query.type == "material_id"
        assert req.query.value == "2dm-1001"
        assert req.k == 10

    def test_similarity_request_feature_vector(self):
        req = SimilarityRequest(
            query=SimilarityQuery(type="feature_vector", value={"tsne_local_H0_mean_pers": 0.5}),
            k=5,
        )
        assert req.query.type == "feature_vector"
        assert "tsne_local_H0_mean_pers" in req.query.value

    def test_local_tda_features(self):
        features = LocalTDAFeatures(
            H0_num=30,
            H0_max_pers=0.8,
            H0_mean_pers=0.35,
            H1_num=5,
            H1_max_pers=0.2,
            H1_mean_pers=0.1,
            H2_num=0,
            H2_max_pers=0.0,
            H2_mean_pers=0.0,
        )
        assert features.H0_num == 30
        assert features.H1_max_pers == 0.2

    def test_global_tda_features(self):
        features = GlobalTDAFeatures(
            montecarlo_H1_max_persistence=0.01,
            montecarlo_H1_num_intervals=18,
            montecarlo_H1_sum_persistence=0.05,
            ulam_H1_max_persistence=0.12,
            ulam_H1_num_intervals=49,
            ulam_H1_sum_persistence=5.8,
        )
        assert features.montecarlo_H1_max_persistence == 0.01
        assert features.ulam_H1_sum_persistence == 5.8


class TestModelService:
    @pytest.fixture
    def mock_model_service(self):
        with patch("tda_api.services.model_service.joblib.load") as mock_load:
            mock_load.return_value = Mock()
            from tda_api.services.model_service import ModelService
            service = ModelService()
            service._loaded = True
            service.feature_names = [
                "tsne_local_H0_num", "tsne_local_H0_max_pers", "tsne_local_H0_mean_pers",
                "tsne_local_H1_num", "tsne_local_H1_max_pers", "tsne_local_H1_mean_pers",
                "tsne_local_H2_num", "tsne_local_H2_max_pers", "tsne_local_H2_mean_pers",
                "montecarlo_H1_max_persistence", "montecarlo_H1_num_intervals", "montecarlo_H1_sum_persistence",
                "ulam_H1_max_persistence", "ulam_H1_num_intervals", "ulam_H1_sum_persistence",
                "simple_H1_max_persistence", "simple_H1_num_intervals", "simple_H1_sum_persistence",
            ]
            service.model = Mock()
            service.scaler = Mock()
            service.scaler.transform = Mock(return_value=np.zeros((1, 18)))
            service.data_df = pd.DataFrame({"material_id": ["2dm-1001"]})
            return service

    def test_prepare_features(self, mock_model_service):
        # _prepare_features expects material_ids list, not features dict
        # Mock the data_df to have the required material
        mock_model_service.data_df = pd.DataFrame({
            "material_id": ["2dm-1001"],
            **{f: [float(i)] for i, f in enumerate(mock_model_service.feature_names)}
        })
        X, found_ids = mock_model_service._prepare_features(["2dm-1001"])
        assert X.shape == (1, 18)
        assert found_ids == ["2dm-1001"]

    def test_compute_h2_kpi(self, mock_model_service):
        features = {
            "montecarlo_H2_sum_persistence": 0.1,
            "montecarlo_H2_num_intervals": 10,
            "ulam_H2_sum_persistence": 0.2,
            "ulam_H2_num_intervals": 20,
            "simple_H2_sum_persistence": 0.0,
            "simple_H2_num_intervals": 0,
        }
        result = mock_model_service._compute_h2_kpi(features)
        # Result is a Pydantic model, access attributes
        assert hasattr(result, "composite")
        assert hasattr(result, "category")
        assert hasattr(result, "montecarlo")


class TestRateLimiting:
    def test_rate_limit_config(self):
        settings = Settings(
            rate_limit_classify=100,
            rate_limit_batch=10,
            rate_limit_search=50,
        )
        assert settings.rate_limit_classify == 100
        assert settings.rate_limit_batch == 10
        assert settings.rate_limit_search == 50


# Integration tests would go here (require running server)
# @pytest.mark.integration
# class TestIntegration:
#     pass


if __name__ == "__main__":
    pytest.main([__file__, "-v"])