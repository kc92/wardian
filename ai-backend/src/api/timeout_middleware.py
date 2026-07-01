"""
API Request Timeout Middleware
Prevents long-running requests from consuming resources.
"""

import asyncio
import logging
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

logger = logging.getLogger(__name__)

class TimeoutMiddleware(BaseHTTPMiddleware):
    """
    Middleware to enforce request timeouts.

    Configuration:
    - Default timeout: 30 seconds
    - Can be customized per-endpoint via headers
    - Kills requests that exceed timeout
    """

    def __init__(self, app, timeout_seconds: int = 30):
        super().__init__(app)
        self.timeout_seconds = timeout_seconds

    async def dispatch(self, request: Request, call_next):
        """
        Process request with timeout enforcement.

        Args:
            request: Incoming HTTP request
            call_next: Next middleware/endpoint handler

        Returns:
            Response or 504 Gateway Timeout error
        """
        try:
            # Allow custom timeout via header (for specific endpoints)
            custom_timeout = request.headers.get("X-Request-Timeout")
            timeout = int(custom_timeout) if custom_timeout else self.timeout_seconds

            # Execute request with timeout
            response = await asyncio.wait_for(
                call_next(request),
                timeout=float(timeout)
            )

            return response

        except asyncio.TimeoutError:
            logger.error(
                f"Request timeout: {request.method} {request.url.path} "
                f"(exceeded {self.timeout_seconds}s)"
            )

            return JSONResponse(
                status_code=504,
                content={
                    "detail": f"Request timeout - exceeded {self.timeout_seconds} seconds",
                    "path": str(request.url.path),
                    "timeout_seconds": self.timeout_seconds
                }
            )

        except Exception as e:
            logger.error(f"Timeout middleware error: {e}")
            raise
