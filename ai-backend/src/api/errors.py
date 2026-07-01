"""Error handling and custom exceptions."""

from typing import Optional, Dict, Any
from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
import logging
import traceback
import uuid

from src.api.models import ErrorResponse, ErrorDetail


logger = logging.getLogger(__name__)


# Custom exceptions
class APIError(Exception):
    """Base API error."""

    def __init__(
        self,
        code: str,
        message: str,
        error_type: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        param: Optional[str] = None,
    ) -> None:
        self.code = code
        self.message = message
        self.error_type = error_type
        self.status_code = status_code
        self.param = param
        super().__init__(message)


class AuthenticationError(APIError):
    """Authentication error."""

    def __init__(self, code: str, message: str, param: Optional[str] = None) -> None:
        super().__init__(
            code=code,
            message=message,
            error_type="authentication_error",
            status_code=status.HTTP_401_UNAUTHORIZED,
            param=param,
        )


class ValidationError_(APIError):
    """Validation error."""

    def __init__(self, message: str, param: Optional[str] = None) -> None:
        super().__init__(
            code="invalid_request",
            message=message,
            error_type="validation_error",
            status_code=status.HTTP_400_BAD_REQUEST,
            param=param,
        )


class QuotaExceededError(APIError):
    """Quota exceeded error."""

    def __init__(
        self,
        message: str = "Monthly message quota exceeded",
        current_usage: Optional[int] = None,
        quota_limit: Optional[int] = None,
        resets_at: Optional[str] = None,
    ) -> None:
        super().__init__(
            code="quota_exceeded",
            message=message,
            error_type="quota_error",
            status_code=status.HTTP_403_FORBIDDEN,
        )
        self.current_usage = current_usage
        self.quota_limit = quota_limit
        self.resets_at = resets_at


class RateLimitError(APIError):
    """Rate limit error."""

    def __init__(self, retry_after: int = 60) -> None:
        super().__init__(
            code="rate_limit_exceeded",
            message="Too many requests. Please slow down.",
            error_type="rate_limit_error",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )
        self.retry_after = retry_after


# Exception handlers
async def api_error_handler(request: Request, exc: APIError) -> JSONResponse:
    """Handle custom API errors."""
    request_id = str(uuid.uuid4())

    logger.error(
        f"API Error: {exc.code} - {exc.message}",
        extra={
            "request_id": request_id,
            "error_code": exc.code,
            "error_type": exc.error_type,
            "path": request.url.path,
        },
    )

    error_detail = ErrorDetail(
        code=exc.code,
        message=exc.message,
        type=exc.error_type,
        param=exc.param,
        request_id=request_id,
    )

    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(error=error_detail).model_dump(),
    )


async def validation_error_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Handle Pydantic validation errors."""
    request_id = str(uuid.uuid4())

    # Extract first validation error for cleaner response
    errors = exc.errors()
    first_error = errors[0] if errors else {}

    field_path = ".".join(str(loc) for loc in first_error.get("loc", []))
    error_msg = first_error.get("msg", "Validation error")

    logger.warning(
        f"Validation error: {field_path} - {error_msg}",
        extra={"request_id": request_id, "path": request.url.path, "errors": errors},
    )

    error_detail = ErrorDetail(
        code="invalid_request",
        message=f"Invalid request: {error_msg}",
        type="validation_error",
        param=field_path if field_path else None,
        request_id=request_id,
    )

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=ErrorResponse(error=error_detail).model_dump(),
    )


async def generic_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle uncaught exceptions."""
    request_id = str(uuid.uuid4())

    logger.error(
        f"Unhandled exception: {str(exc)}",
        extra={
            "request_id": request_id,
            "path": request.url.path,
            "traceback": traceback.format_exc(),
        },
    )

    error_detail = ErrorDetail(
        code="server_error",
        message="An internal server error occurred",
        type="server_error",
        request_id=request_id,
    )

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=ErrorResponse(error=error_detail).model_dump(),
    )


def register_error_handlers(app: Any) -> None:
    """Register all error handlers with FastAPI app."""
    app.add_exception_handler(APIError, api_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(Exception, generic_error_handler)
