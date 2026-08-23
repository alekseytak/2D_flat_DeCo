from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parent.parent.parent.parent / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # App
    APP_NAME: str = "KEM/TDA Materials Lab API"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    WORKERS: int = 1

    # CORS
    CORS_ORIGINS: list[str] = Field(default_factory=lambda: ["*"])
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: list[str] = Field(default_factory=lambda: ["*"])
    CORS_ALLOW_HEADERS: list[str] = Field(default_factory=lambda: ["*"])

    # TDA Pipeline
    TDA_CACHE_ENABLED: bool = True
    TDA_CACHE_PATH: str = "data/stable/tda_6500_pivot.csv"
    TDA_DEFAULT_GEOMETRY: str = "montecarlo"
    TDA_DEFAULT_N_POINTS: int = 256
    TDA_DEFAULT_BACKEND: str = "ripser_cpu"

    # LiteRT-LM
    KEM_LITERTLM_PATH: str = "qwen3-0.6b-kem-tda.litertlm"
    LITERTLM_ENABLED: bool = True

    # KEM profiles (tda | chrono | ethics)
    KEM_PROFILE: str = "tda"
    KEM_LITERTLM_ENABLED: bool = True
    KEM_LITERTLM_BASE: str = ""

    # GGUF (llama.cpp) — working on-device runtime used when LiteRT-LM is unavailable
    # Resolve relative paths from the project root at runtime. Environment
    # overrides remain unchanged and still take precedence through pydantic.
    KEM_GGUF_PATH: str = "gemma3_tda_model_q4_k_m.gguf"
    GGUF_ENABLED: bool = True

    # Data paths
    DATA_STABLE_DIR: str = "data/stable"
    MODELS_DIR: str = "models"

    # TDA Data files
    TDA_6500_CSV: str = "tda_6500_materials_with_hidden_sc.csv"
    TDA_6500_PIVOT_CSV: str = "tda_6500_pivot.csv"
    FEATURE_NAMES_JSON: str = "feature_names.json"

    # Rate limiting (optional)
    RATE_LIMIT_ENABLED: bool = False
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW: int = 60  # seconds

    # Anthropic-compatible API (primary model)
    ANTHROPIC_API_BASE_URL: str = "https://claude-n-codex.com:8443"
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-opus-5"
    ANTHROPIC_API_VERSION: str = "2023-06-01"
    ANTHROPIC_ENABLED: bool = True

    @property
    def data_stable_path(self) -> Path:
        return Path(self.DATA_STABLE_DIR)

    @property
    def models_path(self) -> Path:
        return Path(self.MODELS_DIR)

    @property
    def litertlm_path(self) -> Path:
        return Path(self.KEM_LITERTLM_PATH)

    @property
    def gguf_path(self) -> Path:
        return Path(self.KEM_GGUF_PATH)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
