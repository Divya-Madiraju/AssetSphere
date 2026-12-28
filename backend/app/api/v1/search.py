"""Global tenant-scoped cross-entity search endpoint."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.tenancy import TenantContext, get_tenant_context
from app.schemas.search import GlobalSearchResponse
from app.services.search_service import search_tenant_entities

router = APIRouter(prefix="/search", tags=["Search"])


@router.get("", response_model=GlobalSearchResponse)
def global_search(
    q: str = Query(default="", max_length=120),
    limit: int = Query(default=20, ge=1, le=50),
    ctx: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
) -> GlobalSearchResponse:
    """Search assets, work orders, vendors, POs, departments, and locations."""
    return search_tenant_entities(
        db,
        organization_id=ctx.organization_id,
        query=q,
        limit=limit,
    )
