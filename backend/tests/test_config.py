from __future__ import annotations

import pytest
from app.core.config import Settings, get_settings


class TestSettings:
    """Tests for settings configuration."""

    def test_default_settings(self):
        settings = Settings()
        assert settings.APP_NAME == "KEM/TDA Materials Lab API"
        assert settings.PORT == 8000
        assert settings.HOST == "0.0.0.0"
        assert settings.DEBUG is False

    def test_cors_origins_default(self):
        settings = Settings()
        assert settings.CORS_ORIGINS == ["*"]

    def test_tda_defaults(self):
        settings = Settings()
        assert settings.TDA_DEFAULT_GEOMETRY == "montecarlo"
        assert settings.TDA_DEFAULT_N_POINTS == 256
        assert settings.TDA_DEFAULT_BACKEND == "ripser_cpu"

    def test_litertlm_path(self):
        settings = Settings()
        assert settings.KEM_LITERTLM_PATH == "qwen3-0.6b-kem-tda.litertlm"

    def test_get_settings_cached(self):
        s1 = get_settings()
        s2 = get_settings()
        assert s1 is s2  # Should return cached instance
