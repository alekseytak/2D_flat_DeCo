"""
Pytest configuration and fixtures
"""
import pytest
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from tda_api.core.config import Settings


@pytest.fixture(scope="session")
def settings():
    return Settings(
        api_keys=["test-key-123"],
        model_path="/tmp/test_model.joblib",
        scaler_path="/tmp/test_scaler.joblib",
        knn_index_path="/tmp/test_knn.joblib",
        data_pivot_path="/tmp/test_data.csv",
        data_tsne_path="/tmp/test_tsne.csv",
    )


@pytest.fixture(scope="session")
def event_loop():
    import asyncio
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()