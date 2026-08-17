from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from app.core.config import settings
from app.schemas import (
    TdaPipelineRequest,
    TdaPipelineResponse,
    TdaSearchRequest,
    TdaSearchResponse,
)
from unda_kem_materials_lab.pipeline import run_full_pipeline

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/tda/pipeline", response_model=TdaPipelineResponse)
async def tda_pipeline(request: TdaPipelineRequest) -> TdaPipelineResponse:
    """Run the full TDA analysis pipeline for a material."""
    logger.info(
        "TDA pipeline request: material_id=%s geometry=%s n_points=%d backend=%s",
        request.material_id,
        request.geometry_mode,
        request.n_points,
        request.backend,
    )
    try:
        result = run_full_pipeline(
            material_id=request.material_id,
            geometry_mode=request.geometry_mode,
            n_points=request.n_points,
            backend=request.backend,
            max_radius=request.max_radius,
            max_dimension=request.max_dimension,
        )
    except KeyError as exc:
        logger.warning("Material not found: %s", exc)
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        logger.error("TDA pipeline failed: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    # Check for errors in result (e.g., material not found)
    if result.get("errors"):
        error_msg = result["errors"].get("message", "Unknown error")
        if "not found" in error_msg.lower():
            raise HTTPException(status_code=404, detail=error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

    return TdaPipelineResponse(**result)


@router.post("/tda/search", response_model=TdaSearchResponse)
async def tda_search(request: TdaSearchRequest) -> TdaSearchResponse:
    """Search materials by ID or feature vector using TDA local search."""
    try:
        from tda_local_api import TDALocalSearch
    except ImportError:
        TDALocalSearch = None

    if TDALocalSearch is None:
        raise HTTPException(
            status_code=503,
            detail="TDALocalSearch is not available — tda_local_api.py not found",
        )

    try:
        search = TDALocalSearch()
        if request.material_id is not None:
            result = search.classify(request.material_id)
        else:
            result = search.classify_by_features(request.features)
    except FileNotFoundError as exc:
        logger.warning("TDA search engine unavailable: %s", exc)
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        logger.error("TDA search failed: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return TdaSearchResponse(**result)
