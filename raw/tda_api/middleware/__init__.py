"""
TDA 2D Material Search API - Middleware
"""
import logging
import time
import uuid
from typing import Callable

from fastapi import Request, Response, status
from starlette.middleware.base import BaseHTTPMiddleware

from tda_api.core.config import get_settings

logger = logging.getLogger(__name__)


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Add unique request ID to each request"""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4())[:8])
        request.state.request_id = request_id

        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response


class StructuredLoggingMiddleware(BaseHTTPMiddleware):
    """Structured JSON logging for requests"""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start = time.perf_counter()
        request_id = getattr(request.state, "request_id", "unknown")

        # Log request
        logger.info(
            "Request started",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "query_params": str(request.query_params),
                "client": request.client.host if request.client else "unknown",
            }
        )

        try:
            response = await call_next(request)
            duration = time.perf_counter() - start

            # Log response
            logger.info(
                "Request completed",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "duration_ms": round(duration * 1000, 2),
                }
            )

            return response

        except Exception as e:
            duration = time.perf_counter() - start
            logger.exception(
                "Request failed",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "duration_ms": round(duration * 1000, 2),
                    "error": str(e),
                }
            )
            raise


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Rate limiting middleware with per-endpoint limits"""

    def __init__(self, app, settings=None):
        super().__init__(app)
        self.settings = settings or get_settings()
        self.limits = {
            "/api/v1/classify": self.settings.rate_limit_classify,
            "/api/v1/classify/batch": self.settings.rate_limit_batch,
            "/api/v1/search/similar": self.settings.rate_limit_search,
            "/api/v1/search/flat-candidates": self.settings.rate_limit_search,
            "/health": self.settings.rate_limit_health,
        }
        # In-memory store (use Redis in production)
        self._requests = {}

    def _get_limit(self, path: str) -> int:
        for pattern, limit in self.limits.items():
            if path.startswith(pattern):
                return limit
        return 60  # default

    def _get_client_key(self, request: Request) -> str:
        # Use API key if present, else IP
        auth = request.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            return f"apikey:{auth[7:20]}"
        return f"ip:{request.client.host if request.client else 'unknown'}"

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Skip rate limiting for metrics
        if request.url.path == "/metrics":
            return await call_next(request)

        limit = self._get_limit(request.url.path)
        client_key = self._get_client_key(request)
        now = time.time()

        # Clean old entries
        minute_ago = now - 60
        for key in list(self._requests.keys()):
            self._requests[key] = [t for t in self._requests[key] if t > minute_ago]
            if not self._requests[key]:
                del self._requests[key]

        # Check limit
        if client_key not in self._requests:
            self._requests[client_key] = []

        if len(self._requests[client_key]) >= limit:
            return Response(
                content='{"error": {"message": "Rate limit exceeded", "code": "RATE_LIMITED"}}',
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                media_type="application/json",
                headers={
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": "0",
                    "Retry-After": "60",
                }
            )

        self._requests[client_key].append(now)

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(max(0, limit - len(self._requests[client_key])))
        return response


class AuthMiddleware(BaseHTTPMiddleware):
    """API Key authentication"""

    def __init__(self, app, settings=None):
        super().__init__(app)
        self.settings = settings or get_settings()
        self.api_keys = set(self.settings.api_keys)
        self.public_paths = {"/health", "/metrics", "/docs", "/redoc", "/openapi.json"}

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Allow public paths
        if request.url.path in self.public_paths or request.url.path.startswith("/docs"):
            return await call_next(request)

        # Check API key
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return Response(
                content='{"error": {"message": "Missing or invalid Authorization header", "code": "UNAUTHORIZED"}}',
                status_code=status.HTTP_401_UNAUTHORIZED,
                media_type="application/json",
            )

        api_key = auth[7:]
        if self.api_keys and api_key not in self.api_keys:
            return Response(
                content='{"error": {"message": "Invalid API key", "code": "INVALID_API_KEY"}}',
                status_code=status.HTTP_401_UNAUTHORIZED,
                media_type="application/json",
            )

        return await call_next(request)