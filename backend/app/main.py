from __future__ import annotations

import logging
import sys
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

# Ensure `app` subpackage is importable when running as `backend.app.main`
_this_dir = Path(__file__).resolve().parent
if str(_this_dir.parent) not in sys.path:
    sys.path.insert(0, str(_this_dir.parent))

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.main import api_router
from app.core.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(name)s %(levelname)s %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> Any:
    """Application lifespan: startup and shutdown hooks."""
    logger.info("Starting KEM/TDA Chat API...")
    yield
    logger.info("Shutting down KEM/TDA Chat API...")


app = FastAPI(
    title="KEM/TDA Materials Lab API",
    description=(
        "REST API for the Unda/KEM Materials Lab. "
        "Provides TDA pipeline execution, material search, "
        "and LiteRT-LM powered chat completions."
    ),
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=settings.CORS_ALLOW_METHODS,
    allow_headers=settings.CORS_ALLOW_HEADERS,
)


@app.options("/{path:path}")
async def options_handler(request: Request, path: str):
    """Handle CORS preflight requests."""
    return JSONResponse(content={}, headers={
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
        "Access-Control-Allow-Headers": "*",
    })


@app.middleware("http")
async def log_requests(request: Request, call_next) -> Any:
    """Log incoming requests and response times."""
    start = time.time()
    response = await call_next(request)
    duration = time.time() - start
    logger.info(
        "%s %s %s %.3fs",
        request.method,
        request.url.path,
        response.status_code,
        duration,
    )
    return response


app.include_router(api_router)


# Global error handler for unhandled exceptions
@app.exception_handler(Exception)
async def global_error_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error("Unhandled error on %s %s: %s", request.method, request.url, exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "error": str(exc)},
    )


@app.get("/")
async def chat_ui():
    """Serve the chat UI page."""
    from fastapi.responses import HTMLResponse
    template_path = Path(__file__).resolve().parent.parent.parent / "backend" / "templates" / "chat_gguf.html"
    if template_path.exists():
        return HTMLResponse(content=template_path.read_text(encoding="utf-8"))
    return HTMLResponse(content="<h1>Chat UI not found</h1>", status_code=404)
