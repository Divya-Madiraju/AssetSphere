"""QR code and Code128 barcode SVG label endpoints for assets."""

import uuid

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rbac import Permission
from app.core.tenancy import TenantContext, require_permission
from app.services.asset_service import get_asset
from app.services.barcode_service import generate_barcode_svg, generate_qr_svg

router = APIRouter(prefix="/assets", tags=["Asset Identification"])


@router.get("/{asset_id}/qr", summary="Generate SVG QR code for an asset")
def get_asset_qr(
    asset_id: uuid.UUID,
    ctx: TenantContext = Depends(require_permission(Permission.ASSETS_READ)),
    db: Session = Depends(get_db),
) -> Response:
    """Return an SVG QR code encoding the asset's payload."""
    asset = get_asset(db, organization_id=ctx.organization_id, asset_id=asset_id)
    svg = generate_qr_svg(asset.qr_payload)
    return Response(content=svg, media_type="image/svg+xml")


@router.get("/{asset_id}/barcode", summary="Generate SVG Code128 barcode for an asset")
def get_asset_barcode(
    asset_id: uuid.UUID,
    ctx: TenantContext = Depends(require_permission(Permission.ASSETS_READ)),
    db: Session = Depends(get_db),
) -> Response:
    """Return an SVG Code128 barcode label with the asset tag and name."""
    asset = get_asset(db, organization_id=ctx.organization_id, asset_id=asset_id)
    svg = generate_barcode_svg(asset.barcode_value, label=asset.name)
    return Response(content=svg, media_type="image/svg+xml")
