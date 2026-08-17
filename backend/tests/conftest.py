from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
@pytest.fixture(scope="session")
def client() -> TestClient:
    """Test client for FastAPI app."""
    return TestClient(app)
@pytest.fixture
def sample_tda_request() -> dict:
    """Sample TDA pipeline request."""
    return {
        "material_id": "test-material-001",
        "geometry_mode": "montecarlo",
        "n_points": 256,
        "backend": "ripser_cpu",
        "max_radius": 1.0,
        "max_dimension": 2,
    }
@pytest.fixture
def sample_chat_request() -> dict:
    """Sample chat completion request."""
    return {
        "model": "qwen3-0.6b-kem-tda",
        "messages": [
            {"role": "user", "content": "Explain H1 persistent homology"}
        ],
        "temperature": 0.7,
        "max_tokens": 256,
        "stream": False,
    }
