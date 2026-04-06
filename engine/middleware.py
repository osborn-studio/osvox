"""Request Middleware — cross-cutting concerns for all API requests.

Uses raw ASGI middleware (not BaseHTTPMiddleware) to avoid
blocking WebSocket connections.
"""

from __future__ import annotations

import logging
import time
import uuid
from typing import Any

logger = logging.getLogger(__name__)


class RequestLoggingMiddleware:
    """Log every HTTP request with method, path, status, and duration.

    Raw ASGI middleware — compatible with WebSocket (passes through).
    """

    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            # Pass WebSocket and lifespan through unchanged
            await self.app(scope, receive, send)
            return

        start = time.monotonic()
        path = scope.get("path", "")
        method = scope.get("method", "")
        status_code = 0

        async def send_wrapper(message):
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message.get("status", 0)
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            duration = (time.monotonic() - start) * 1000
            if path != "/health":
                logger.info(
                    "%s %s → %d (%.1fms)",
                    method, path, status_code, duration,
                )
