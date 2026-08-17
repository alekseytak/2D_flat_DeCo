"""
TDA 2D Material Search API - Main Application
"""
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_client import Counter, Histogram, generate_latest
from starlette.responses import Response

from tda_api.core.config import get_settings
from tda_api.middleware import (
    RequestIDMiddleware,
    StructuredLoggingMiddleware,
    RateLimitMiddleware,
    AuthMiddleware,
)
from typing import Dict, List

from tda_api.schemas import (
    ClassifyRequest,
    ClassifyBatchRequest,
    ClassifyBatchResponse,
    SimilarityRequest,
    SimilarityResponse,
    FlatCandidateSearchRequest,
    FlatCandidateSearchResponse,
    ModelInfo,
    HealthResponse,
    ErrorResponse,
)
from tda_api.services.model_service import ModelService, get_model_service

settings = get_settings()

# Prometheus metrics
REQUEST_COUNT = Counter("tda_requests_total", "Total requests", ["endpoint", "status"])
REQUEST_LATENCY = Histogram("tda_request_latency_seconds", "Request latency", ["endpoint"])

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("tda_api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("Starting TDA 2D Material Search API")
    model_service = get_model_service()
    await model_service.load_model()
    logger.info("API ready")

    yield

    # Shutdown
    logger.info("Shutting down")


app = FastAPI(
    title="TDA 2D Material Search API",
    description="Topological Data Analysis for 2D Material Classification & Search",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# Middleware (order matters - outermost first)
app.add_middleware(RequestIDMiddleware)
app.add_middleware(StructuredLoggingMiddleware)
app.add_middleware(RateLimitMiddleware)
if settings.api_keys:
    app.add_middleware(AuthMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


# Health endpoint
@app.get("/health", response_model=HealthResponse)
async def health_check():
    model_service = get_model_service()
    return HealthResponse(
        status="healthy" if model_service.is_loaded else "unhealthy",
        version="1.0.0",
        model_version=model_service.settings.model_version,
        model_loaded=model_service.is_loaded,
        index_ready=model_service.knn_index is not None,
        uptime_seconds=0.0,  # TODO: track uptime
    )


@app.get("/metrics")
async def metrics():
    return Response(content=generate_latest(), media_type="text/plain")


# Classification endpoints
@app.post("/api/v1/classify", response_model=List[Dict])
async def classify(request: ClassifyRequest, model: ModelService = Depends(get_model_service)):
    REQUEST_COUNT.labels(endpoint="classify", status="started").inc()
    with REQUEST_LATENCY.labels(endpoint="classify").time():
        try:
            results = []
            for mat_id in request.material_ids:
                result = await model.classify_material(
                    material_id=mat_id,
                    tasks=request.tasks,
                    include_features=request.include_features,
                    include_h2_kpi=request.include_h2_kpi,
                )
                results.append(result)
            REQUEST_COUNT.labels(endpoint="classify", status="success").inc()
            return results
        except ValueError as e:
            REQUEST_COUNT.labels(endpoint="classify", status="not_found").inc()
            raise HTTPException(status_code=404, detail=str(e))
        except Exception as e:
            REQUEST_COUNT.labels(endpoint="classify", status="error").inc()
            logger.exception("Classification failed")
            raise HTTPException(status_code=500, detail="Internal error")


@app.post("/api/v1/classify/batch", response_model=ClassifyBatchResponse)
async def classify_batch(request: ClassifyBatchRequest):
    """Async batch classification (returns batch_id)"""
    import uuid
    batch_id = str(uuid.uuid4())[:8]
    # TODO: Implement with Celery/Redis queue
    return ClassifyBatchResponse(
        batch_id=batch_id,
        status="accepted",
        estimated_completion_seconds=len(request.material_ids) * 0.1,
        results_url=f"/api/v1/batch/{batch_id}/results",
    )


# Similarity search
@app.post("/api/v1/search/similar", response_model=SimilarityResponse)
async def search_similar(request: SimilarityRequest, model: ModelService = Depends(get_model_service)):
    REQUEST_COUNT.labels(endpoint="search_similar", status="started").inc()
    with REQUEST_LATENCY.labels(endpoint="search_similar").time():
        # Get query vector
        if request.query.type == "material_id":
            features = model.get_features(request.query.value)
            if features is None:
                raise HTTPException(404, f"Material {request.query.value} not found")
            # Extract TDA features from the nested structure
            tda_features = features.get("tda_features", {})
            combined = {**tda_features.get("global", {}), **tda_features.get("local_tsne", {})}
            X = model._prepare_features(combined)
            query_vector = X[0]
        else:
            # Feature vector provided
            query_vector = np.array([request.query.value.get(f, 0) for f in model.feature_names])

        results = model.search_similar(
            query_vector=query_vector,
            k=request.k,
            feature_space=request.feature_space,
            filters=request.filters,
        )

        REQUEST_COUNT.labels(endpoint="search_similar", status="success").inc()
        return SimilarityResponse(
            query_id=request.query.value if request.query.type == "material_id" else "feature_vector",
            results=results,
            feature_space=request.feature_space,
            k=request.k,
        )


# Flat candidate search
@app.post("/api/v1/search/flat-candidates", response_model=FlatCandidateSearchResponse)
async def search_flat_candidates(request: FlatCandidateSearchRequest, model: ModelService = Depends(get_model_service)):
    REQUEST_COUNT.labels(endpoint="search_flat", status="started").inc()
    with REQUEST_LATENCY.labels(endpoint="search_flat").time():
        # Filter materials by flat probability
        # TODO: Implement actual filtering from database
        candidates = []
        for _, row in model.data_df.head(request.limit).iterrows():
            candidates.append({
                "material_id": row["material_id"],
                "formula": row.get("formula", ""),
                "flat_probability": 0.9,
                "flatness_estimate": 0.95,
                "space_group": int(row.get("space_group", 0)),
                "sublattice_element": row.get("sublattice_element", ""),
                "h2_complexity": 0.1,
                "tsne_coords": {"x": 0, "y": 0, "z": 0},
            })

        REQUEST_COUNT.labels(endpoint="search_flat", status="success").inc()
        return FlatCandidateSearchResponse(
            candidates=candidates,
            total_matching=len(candidates),
            returned=len(candidates),
        )


# Model info
@app.get("/api/v1/model/info", response_model=ModelInfo)
async def model_info(model: ModelService = Depends(get_model_service)):
    return model.get_model_info()


# Features endpoint
@app.get("/api/v1/materials/{material_id}/features")
async def get_features(material_id: str, model: ModelService = Depends(get_model_service)):
    features = model.get_features(material_id)
    if features is None:
        raise HTTPException(404, f"Material {material_id} not found")
    return features


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.exception("Unhandled error")
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error={"message": "Internal server error", "code": "INTERNAL_ERROR"},
            request_id=getattr(request.state, "request_id", "unknown"),
        ).model_dump(),
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.api_host, port=settings.api_port, workers=settings.api_workers)