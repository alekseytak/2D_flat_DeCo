from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from app.crud import get_material_meta
from app.schemas import MaterialMetaResponse

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/materials/{material_id}", response_model=MaterialMetaResponse)
async def get_material(material_id: str) -> MaterialMetaResponse:
    """Get metadata for a material by its ID."""
    meta = get_material_meta(material_id)
    if meta is None:
        raise HTTPException(status_code=404, detail=f"Material '{material_id}' not found")
    return MaterialMetaResponse(**meta)
