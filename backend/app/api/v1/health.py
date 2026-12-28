"""Liveness and readiness healthcheck endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("", summary="Liveness probe")
def health_live() -> dict[str, str]:
    """Return basic application liveness status."""
    settings = get_settings()
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.APP_ENV,
    }


@router.get("/ready", summary="Database readiness probe")
def health_ready(db: Session = Depends(get_db)) -> dict[str, str]:
    """Verify database connectivity before serving traffic."""
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection unavailable",
        ) from exc
    return {"status": "ready", "database": "connected"}
