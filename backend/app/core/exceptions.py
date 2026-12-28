"""Domain exception hierarchy and unified FastAPI exception handlers."""

import logging
from typing import Any

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

logger = logging.getLogger("assetsphere.exceptions")


class AssetSphereError(Exception):
    """Base domain exception mapped to structured HTTP error responses."""

    status_code: int = status.HTTP_400_BAD_REQUEST
    code: str = "domain_error"

    def __init__(
        self,
        message: str,
        *,
        code: str | None = None,
        status_code: int | None = None,
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        if code is not None:
            self.code = code
        if status_code is not None:
            self.status_code = status_code
        self.details = details


class BadRequestError(AssetSphereError):
    """Raised when input semantics or workflow preconditions fail."""

    status_code = status.HTTP_400_BAD_REQUEST
    code = "bad_request"


class UnauthorizedError(AssetSphereError):
    """Raised when authentication credentials or tokens are invalid."""

    status_code = status.HTTP_401_UNAUTHORIZED
    code = "unauthorized"


class ForbiddenError(AssetSphereError):
    """Raised when actor lacks required RBAC or tenant permission."""

    status_code = status.HTTP_403_FORBIDDEN
    code = "forbidden"


class NotFoundError(AssetSphereError):
    """Raised when a tenant-scoped resource does not exist."""

    status_code = status.HTTP_404_NOT_FOUND
    code = "not_found"


class ConflictError(AssetSphereError):
    """Raised on uniqueness or state conflict."""

    status_code = status.HTTP_409_CONFLICT
    code = "conflict"


class ValidationDomainError(AssetSphereError):
    """Raised for semantic business validation errors."""

    status_code = 422
    code = "validation_error"


def _request_id(request: Request) -> str:
    state_id = getattr(request.state, "request_id", None)
    if isinstance(state_id, str) and state_id:
        return state_id
    return request.headers.get("X-Request-ID") or "-"


def _error_payload(
    request: Request,
    code: str,
    detail: str,
    details: Any = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "code": code,
        "detail": detail,
        "request_id": _request_id(request),
    }
    if details is not None:
        payload["errors"] = details
    return payload


def register_exception_handlers(app: FastAPI) -> None:
    """Attach global error handlers producing consistent JSON envelopes."""

    @app.exception_handler(AssetSphereError)
    async def handle_domain_error(request: Request, exc: AssetSphereError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(request, exc.code, exc.message, exc.details),
        )

    @app.exception_handler(HTTPException)
    async def handle_http_exception(request: Request, exc: HTTPException) -> JSONResponse:
        detail = exc.detail if isinstance(exc.detail, str) else "Request failed"
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(request, "http_error", detail),
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        formatted = [
            {
                "field": ".".join(str(part) for part in err.get("loc", [])),
                "message": err.get("msg", "Invalid value"),
                "type": err.get("type", "value_error"),
            }
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content=_error_payload(request, "validation_error", "Validation failed", formatted),
        )

    @app.exception_handler(IntegrityError)
    async def handle_integrity_error(request: Request, _exc: IntegrityError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content=_error_payload(
                request,
                "conflict",
                "Database integrity or uniqueness constraint failed",
            ),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled_exception", exc_info=exc)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=_error_payload(
                request,
                "internal_error",
                "An unexpected internal error occurred",
            ),
        )
