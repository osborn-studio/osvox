"""Request Middleware — cross-cutting concerns for all API requests.

Handles:
- Request logging with timing
- Error standardization
- CORS headers for SwiftUI WebView fallback
- Request ID tracking
"""

from __future__ import annotations

import logging
import time
import uuid
from typing import Any

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log every request with method, path, status, and duration."""

    async def dispatch(self, request: Request, call_next):
        request_id = str(uuid.uuid4())[:8]
        start = time.monotonic()

        # Attach request ID
        request.state.request_id = request_id

        try:
            response = await call_next(request)
            duration = (time.monotonic() - start) * 1000

            # Skip health check spam
            if request.url.path != "/health":
                logger.info(
                    "[%s] %s %s → %d (%.1fms)",
                    request_id, request.method, request.url.path,
                    response.status_code, duration,
                )

            response.headers["X-Request-ID"] = request_id
            response.headers["X-Duration-Ms"] = f"{duration:.1f}"
            return response

        except Exception as e:
            duration = (time.monotonic() - start) * 1000
            logger.error(
                "[%s] %s %s → ERROR (%.1fms): %s",
                request_id, request.method, request.url.path,
                duration, str(e)[:200],
            )
            raise


class CORSMiddleware:
    """Simple CORS middleware for SwiftUI WebView compatibility."""

    def __init__(self, app, allowed_origins: list[str] | None = None):
        self.app = app
        self.origins = allowed_origins or ["*"]

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            async def send_with_cors(message):
                if message["type"] == "http.response.start":
                    headers = dict(message.get("headers", []))
                    headers[b"access-control-allow-origin"] = b"*"
                    headers[b"access-control-allow-methods"] = b"GET, POST, PUT, DELETE, OPTIONS"
                    headers[b"access-control-allow-headers"] = b"*"
                    message["headers"] = list(headers.items())
                await send(message)
            await self.app(scope, receive, send_with_cors)
        else:
            await self.app(scope, receive, send)


class ErrorStandardizer:
    """Standardize error responses to consistent JSON format."""

    @staticmethod
    def format_error(status_code: int, detail: str, request_id: str = "") -> dict:
        return {
            "error": True,
            "status_code": status_code,
            "detail": detail,
            "request_id": request_id,
        }
