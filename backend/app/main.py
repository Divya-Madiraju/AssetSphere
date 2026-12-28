"""FastAPI application factory and runtime middleware registration."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import RequestLoggingMiddleware, get_logger, setup_logging
from app.core.security_headers import SecurityHeadersMiddleware


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Initialize logging and storage directories on startup."""
    settings = get_settings()
    setup_logging(debug=settings.DEBUG)
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    logger = get_logger("assetsphere.lifecycle")
    logger.info("application_started", extra={"environment": settings.APP_ENV})
    yield
    logger.info("application_stopped")


def create_app() -> FastAPI:
    """Construct and configure the AssetSphere FastAPI application."""
    settings = get_settings()
    application = FastAPI(
        title=f"{settings.APP_NAME} Enterprise Asset Management API",
        version=settings.APP_VERSION,
        description=(
            "Enterprise multi-tenant SaaS API for asset lifecycle, maintenance, "
            "procurement, depreciation, warranties, inspections, and analytics."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.add_middleware(SecurityHeadersMiddleware)
    application.add_middleware(RequestLoggingMiddleware)
    register_exception_handlers(application)

    application.include_router(api_router, prefix=settings.API_V1_PREFIX)

    @application.get("/health", tags=["Health"], summary="Root liveness probe")
    def root_health() -> dict[str, str]:
        return {"status": "ok", "service": settings.APP_NAME, "version": settings.APP_VERSION}

    return application


app = create_app()
