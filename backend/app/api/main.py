from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import health, chat, tda, materials, explain

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(chat.router, prefix="/v1", tags=["chat"])
api_router.include_router(tda.router, prefix="/v1", tags=["tda"])
api_router.include_router(materials.router, prefix="/v1", tags=["materials"])
api_router.include_router(explain.router, prefix="/v1", tags=["tda"])
