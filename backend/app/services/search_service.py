"""Tenant-scoped global search across assets, work orders, vendors, POs, and structure."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.asset import Asset
from app.models.maintenance import WorkOrder
from app.models.procurement import PurchaseOrder, Vendor
from app.models.structure import Department, Location
from app.schemas.search import GlobalSearchResponse, SearchHit


def search_tenant_entities(
    db: Session,
    *,
    organization_id: uuid.UUID,
    query: str,
    limit: int = 20,
) -> GlobalSearchResponse:
    """Search assets, work orders, vendors, purchase orders, departments, and locations."""
    term = query.strip()
    if not term:
        return GlobalSearchResponse(query=query, total=0, results=[])

    pattern = f"%{term}%"
    hits: list[SearchHit] = []
    per_type = max(3, limit // 4)

    assets = list(
        db.scalars(
            select(Asset)
            .where(
                Asset.organization_id == organization_id,
                Asset.name.ilike(pattern)
                | Asset.asset_tag.ilike(pattern)
                | Asset.serial_number.ilike(pattern),
            )
            .order_by(Asset.asset_tag.asc())
            .limit(per_type)
        ).all()
    )
    for asset in assets:
        hits.append(
            SearchHit(
                entity_type="asset",
                entity_id=asset.id,
                title=f"{asset.asset_tag} — {asset.name}",
                subtitle=f"Status: {asset.status} | Condition: {asset.condition}",
                route=f"/assets/{asset.id}",
            )
        )

    work_orders = list(
        db.scalars(
            select(WorkOrder)
            .where(
                WorkOrder.organization_id == organization_id,
                WorkOrder.work_order_number.ilike(pattern) | WorkOrder.title.ilike(pattern),
            )
            .order_by(WorkOrder.work_order_number.asc())
            .limit(per_type)
        ).all()
    )
    for wo in work_orders:
        hits.append(
            SearchHit(
                entity_type="work_order",
                entity_id=wo.id,
                title=f"{wo.work_order_number} — {wo.title}",
                subtitle=f"{wo.maintenance_type} | {wo.status} ({wo.priority})",
                route="/maintenance",
            )
        )

    vendors = list(
        db.scalars(
            select(Vendor)
            .where(
                Vendor.organization_id == organization_id,
                Vendor.name.ilike(pattern) | Vendor.code.ilike(pattern),
            )
            .order_by(Vendor.code.asc())
            .limit(per_type)
        ).all()
    )
    for v in vendors:
        hits.append(
            SearchHit(
                entity_type="vendor",
                entity_id=v.id,
                title=f"{v.code} — {v.name}",
                subtitle=v.email or "Vendor",
                route="/procurement",
            )
        )

    pos = list(
        db.scalars(
            select(PurchaseOrder)
            .where(
                PurchaseOrder.organization_id == organization_id,
                PurchaseOrder.po_number.ilike(pattern),
            )
            .order_by(PurchaseOrder.po_number.asc())
            .limit(per_type)
        ).all()
    )
    for po in pos:
        hits.append(
            SearchHit(
                entity_type="purchase_order",
                entity_id=po.id,
                title=po.po_number,
                subtitle=f"PO Status: {po.status} | Total: {po.total_amount}",
                route="/procurement",
            )
        )

    depts = list(
        db.scalars(
            select(Department)
            .where(
                Department.organization_id == organization_id,
                Department.name.ilike(pattern) | Department.code.ilike(pattern),
            )
            .order_by(Department.code.asc())
            .limit(3)
        ).all()
    )
    for dept in depts:
        hits.append(
            SearchHit(
                entity_type="department",
                entity_id=dept.id,
                title=f"{dept.code} — {dept.name}",
                subtitle="Department",
                route="/settings",
            )
        )

    locs = list(
        db.scalars(
            select(Location)
            .where(
                Location.organization_id == organization_id,
                Location.name.ilike(pattern) | Location.code.ilike(pattern),
            )
            .order_by(Location.code.asc())
            .limit(3)
        ).all()
    )
    for loc in locs:
        hits.append(
            SearchHit(
                entity_type="location",
                entity_id=loc.id,
                title=f"{loc.code} — {loc.name}",
                subtitle=loc.city or "Location",
                route="/settings",
            )
        )

    trimmed = hits[:limit]
    return GlobalSearchResponse(query=query, total=len(trimmed), results=trimmed)
