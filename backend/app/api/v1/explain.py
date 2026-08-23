from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.core.config import settings
from app.engine import KNOWN_PROFILES
from app.services import tda_explainer

logger = logging.getLogger(__name__)

router = APIRouter()

VALID_PROFILES = set(KNOWN_PROFILES)


class TdaExplainRequest(BaseModel):
    material_id: str = Field(..., description="Material identifier")
    profile: str | None = Field(
        None, description="KEM profile selector (tda | chrono | ethics)"
    )
    question: str | None = Field(
        None, description="Optional, limited user question about the material"
    )


@router.post("/tda/explain")
async def tda_explain(request: TdaExplainRequest) -> dict:
    """Two-layer TDA explainability: measured facts first, LLM explanation second.

    Runs the TDA pipeline for the material, builds a validated fact packet,
    and returns a structured explanation (Measured / Derived / Interpretation
    / Limitations). When no local LLM is available, a deterministic
    fact-based explanation is returned — never an empty response.
    """
    profile = request.profile or settings.KEM_PROFILE
    if profile not in VALID_PROFILES:
        raise HTTPException(
            status_code=422,
            detail={
                "error": "invalid_profile",
                "valid_profiles": sorted(VALID_PROFILES),
            },
        )

    try:
        from unda_kem_materials_lab.pipeline import run_full_pipeline

        result = run_full_pipeline(material_id=request.material_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        logger.error("TDA explain pipeline failed: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    if result.get("errors"):
        error_msg = result["errors"].get("message", "pipeline error")
        # Keep explain consistent with the pipeline/materials endpoints.
        # run_full_pipeline reports lookup failures in its structured error path.
        status_code = 404 if "not found" in error_msg.lower() else 500
        raise HTTPException(status_code=status_code, detail=error_msg)

    explanation = tda_explainer.explain(
        result,
        material_id=request.material_id,
        profile=profile,
        question=request.question,
    )
    explanation["model_profile"] = profile
    return explanation
