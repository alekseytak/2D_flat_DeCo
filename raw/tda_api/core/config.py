"""
TDA 2D Material Search API - Configuration
"""
from functools import lru_cache
from typing import List, Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # App
    app_name: str = "tda-2d-api"
    app_version: str = "1.0.0"
    debug: bool = False
    log_level: str = "INFO"

    # API
    api_prefix: str = "/api/v1"
    host: str = "0.0.0.0"
    port: int = 8080
    workers: int = 4
    timeout: int = 30

    # Model
    model_version: str = "rf_combined_v1"
    model_path: str = "/models/rf_combined_v1.joblib"
    scaler_path: str = "/models/scaler_v1.joblib"
    knn_index_path: str = "/models/knn_combined_v1.joblib"

    # Data
    data_pivot_path: str = "/data/tda_244_pivot.csv"
    data_tsne_path: str = "/data/tsne_embedding.csv"

    # Features
    local_features: List[str] = Field(default_factory=lambda: [
        "tsne_local_H0_num",
        "tsne_local_H0_max_pers",
        "tsne_local_H0_mean_pers",
        "tsne_local_H1_num",
        "tsne_local_H1_max_pers",
        "tsne_local_H1_mean_pers",
        "tsne_local_H2_num",
        "tsne_local_H2_max_pers",
        "tsne_local_H2_mean_pers",
    ])
    global_features: List[str] = Field(default_factory=lambda: [
        "simple_H1_max_persistence",
        "simple_H1_num_intervals",
        "simple_H1_sum_persistence",
        "montecarlo_H1_max_persistence",
        "montecarlo_H1_num_intervals",
        "montecarlo_H1_sum_persistence",
        "ulam_H1_max_persistence",
        "ulam_H1_num_intervals",
        "ulam_H1_sum_persistence",
    ])

    # Rate limits (requests per minute)
    rate_limit_classify: int = 100
    rate_limit_batch: int = 10
    rate_limit_search: int = 50
    rate_limit_health: int = 200

    # Auth
    api_keys: List[str] = Field(default_factory=list)
    jwt_secret: Optional[str] = None
    jwt_algorithm: str = "HS256"

    # Feature Store (Feast)
    feast_registry: str = "s3://tda-feast/registry.db"
    feast_redis_url: str = "redis://redis:6379"

    # Vector Search (Qdrant)
    qdrant_url: str = "http://qdrant:6333"
    qdrant_collection: str = "tda_combined_v1"
    qdrant_hnsw_ef: int = 128

    # Monitoring
    prometheus_port: int = 9090
    otel_endpoint: str = "http://jaeger:4317"
    otel_service_name: str = "tda-2d-api"
    debug_sample_rate: float = 0.01

    # CORS
    cors_origins: List[str] = Field(default_factory=lambda: ["*"])
    cors_allow_credentials: bool = True


@lru_cache
def get_settings() -> Settings:
    return Settings()