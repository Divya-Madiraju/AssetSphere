"""Enterprise analytics dashboard API endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rbac import Permission
from app.core.tenancy import TenantContext, require_permission
from app.schemas.analytics import EnterpriseAnalyticsResponse
from app.services.analytics_service import get_enterprise_analytics

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview", response_model=EnterpriseAnalyticsResponse)
def get_overview_analytics(
    ctx: TenantContext = Depends(require_permission(Permission.ANALYTICS_READ)),
    db: Session = Depends(get_db),
) -> EnterpriseAnalyticsResponse:
    """Return cross-module enterprise asset, maintenance, depreciation, and spend analytics."""
    return get_enterprise_analytics(db, organization_id=ctx.organization_id)
