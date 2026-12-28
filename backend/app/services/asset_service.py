"""Core Asset registration, unique tag generation, multi-filter listing, and CRUD."""

import uuid
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ValidationDomainError
from app.core.pagination import paginate_model
from app.core.tenancy import get_scoped_record
from app.models.asset import Asset, AssetLifecycleEvent
from app.models.structure import AssetCategory, Department, Location
from app.models.user import User
from app.schemas.asset import AssetCreate, AssetUpdate
from app.services.audit_service import record_audit_log


def generate_unique_asset_tag(db: Session, *, organization_id: uuid.UUID) -> str:
    """Generate a sequential organization-scoped asset tag (AST-YYYY-NNNN)."""
    year = datetime.now(UTC).year
    prefix = f"AST-{year}-"
    existing_count = int(
        db.execute(
            select(func.count(Asset.id)).where(
                Asset.organization_id == organization_id,
                Asset.asset_tag.like(f"{prefix}%"),
            )
        ).scalar_one()
        or 0
    )
    seq = existing_count + 1
    while True:
        candidate = f"{prefix}{seq:04d}"
        exists = db.scalars(
            select(Asset.id).where(
                Asset.organization_id == organization_id,
                Asset.asset_tag == candidate,
            )
        ).first()
        if exists is None:
            return candidate
        seq += 1


def _validate_asset_relations(
    db: Session,
    *,
    organization_id: uuid.UUID,
    category_id: uuid.UUID | None,
    department_id: uuid.UUID | None,
    location_id: uuid.UUID | None,
    custodian_user_id: uuid.UUID | None,
) -> AssetCategory | None:
    category: AssetCategory | None = None
    if category_id is not None:
        category = get_scoped_record(
            db,
            AssetCategory,
            category_id,
            organization_id,
            resource_name="Asset category",
        )
    if department_id is not None:
        get_scoped_record(
            db,
            Department,
            department_id,
            organization_id,
            resource_name="Department",
        )
    if location_id is not None:
        get_scoped_record(
            db,
            Location,
            location_id,
            organization_id,
            resource_name="Location",
        )
    if custodian_user_id is not None:
        get_scoped_record(
            db,
            User,
            custodian_user_id,
            organization_id,
            resource_name="Custodian user",
        )
    return category


def list_assets(
    db: Session,
    *,
    organization_id: uuid.UUID,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    status: str | None = None,
    condition: str | None = None,
    category_id: uuid.UUID | None = None,
    department_id: uuid.UUID | None = None,
    location_id: uuid.UUID | None = None,
    custodian_user_id: uuid.UUID | None = None,
    min_cost: Decimal | None = None,
    max_cost: Decimal | None = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
) -> tuple[list[Asset], int]:
    """Query tenant assets with advanced filtering and dynamic sorting."""
    stmt = select(Asset).where(Asset.organization_id == organization_id)

    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            Asset.name.ilike(pattern)
            | Asset.asset_tag.ilike(pattern)
            | Asset.serial_number.ilike(pattern)
            | Asset.manufacturer.ilike(pattern)
            | Asset.model_name.ilike(pattern)
        )
    if status:
        stmt = stmt.where(Asset.status == status)
    if condition:
        stmt = stmt.where(Asset.condition == condition)
    if category_id is not None:
        stmt = stmt.where(Asset.category_id == category_id)
    if department_id is not None:
        stmt = stmt.where(Asset.department_id == department_id)
    if location_id is not None:
        stmt = stmt.where(Asset.location_id == location_id)
    if custodian_user_id is not None:
        stmt = stmt.where(Asset.custodian_user_id == custodian_user_id)
    if min_cost is not None:
        stmt = stmt.where(Asset.purchase_cost >= min_cost)
    if max_cost is not None:
        stmt = stmt.where(Asset.purchase_cost <= max_cost)

    sort_map = {
        "created_at": Asset.created_at,
        "name": Asset.name,
        "asset_tag": Asset.asset_tag,
        "purchase_cost": Asset.purchase_cost,
        "current_book_value": Asset.current_book_value,
        "status": Asset.status,
    }
    sort_col = sort_map.get(sort_by, Asset.created_at)
    stmt = stmt.order_by(sort_col.asc() if sort_order == "asc" else sort_col.desc())

    return paginate_model(db, stmt, Asset, page=page, page_size=page_size)


def create_asset(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    actor_email: str | None,
    payload: AssetCreate,
    vendor_id: uuid.UUID | None = None,
    purchase_order_id: uuid.UUID | None = None,
) -> Asset:
    """Register a new asset, resolving tag and category depreciation defaults."""
    category = _validate_asset_relations(
        db,
        organization_id=organization_id,
        category_id=payload.category_id,
        department_id=payload.department_id,
        location_id=payload.location_id,
        custodian_user_id=payload.custodian_user_id,
    )

    tag = (
        payload.asset_tag.strip().upper()
        if payload.asset_tag and payload.asset_tag.strip()
        else generate_unique_asset_tag(db, organization_id=organization_id)
    )
    if db.scalars(
        select(Asset.id).where(
            Asset.organization_id == organization_id,
            Asset.asset_tag == tag,
        )
    ).first():
        raise ConflictError(f"Asset tag '{tag}' already exists")

    cost = payload.purchase_cost.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if payload.salvage_value is not None:
        salvage = payload.salvage_value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    elif category is not None:
        salvage = (cost * category.default_salvage_percent / Decimal("100")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
    else:
        salvage = Decimal("0.00")

    if salvage > cost:
        raise ValidationDomainError("Salvage value cannot exceed purchase cost")

    useful_life = (
        payload.useful_life_months
        or (category.default_useful_life_months if category is not None else 60)
    )
    dep_method = (
        payload.depreciation_method
        or (category.default_depreciation_method if category is not None else "straight_line")
    )
    effective_status = (
        "assigned"
        if payload.custodian_user_id is not None and payload.status == "in_stock"
        else payload.status
    )

    asset = Asset(
        organization_id=organization_id,
        asset_tag=tag,
        serial_number=payload.serial_number.strip() if payload.serial_number else None,
        name=payload.name.strip(),
        description=payload.description,
        category_id=payload.category_id,
        department_id=payload.department_id,
        location_id=payload.location_id,
        custodian_user_id=payload.custodian_user_id,
        status=effective_status,
        condition=payload.condition,
        manufacturer=payload.manufacturer,
        model_name=payload.model_name,
        purchase_date=payload.purchase_date,
        in_service_date=payload.in_service_date or payload.purchase_date,
        purchase_cost=cost,
        salvage_value=salvage,
        useful_life_months=useful_life,
        depreciation_method=dep_method,
        declining_factor=payload.declining_factor,
        accumulated_depreciation=Decimal("0.00"),
        current_book_value=cost,
        vendor_id=vendor_id,
        purchase_order_id=purchase_order_id,
        qr_payload=f"assetsphere://asset/{tag}",
        barcode_value=tag,
        metadata_json=payload.metadata_json,
    )
    db.add(asset)
    db.flush()

    db.add(
        AssetLifecycleEvent(
            organization_id=organization_id,
            asset_id=asset.id,
            actor_user_id=actor_user_id,
            event_type="registered",
            title=f"Asset {tag} registered",
            description=f"Initial status: {asset.status}, purchase cost: {cost}",
            details_json={"asset_tag": tag, "purchase_cost": str(cost)},
        )
    )
    record_audit_log(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        actor_email=actor_email,
        action="asset.created",
        entity_type="asset",
        entity_id=str(asset.id),
        summary=f"Registered asset {tag} ({asset.name})",
        changes={"asset_tag": tag, "purchase_cost": str(cost), "status": asset.status},
    )
    db.commit()
    db.refresh(asset)
    return asset


def get_asset(
    db: Session,
    *,
    organization_id: uuid.UUID,
    asset_id: uuid.UUID,
) -> Asset:
    """Fetch a tenant-scoped Asset by UUID."""
    return get_scoped_record(db, Asset, asset_id, organization_id, resource_name="Asset")


def update_asset(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    actor_email: str | None,
    asset_id: uuid.UUID,
    payload: AssetUpdate,
) -> Asset:
    """Update asset details while preserving tenant-scoped relations."""
    asset = get_asset(db, organization_id=organization_id, asset_id=asset_id)
    data = payload.model_dump(exclude_unset=True)

    _validate_asset_relations(
        db,
        organization_id=organization_id,
        category_id=data.get("category_id"),
        department_id=data.get("department_id"),
        location_id=data.get("location_id"),
        custodian_user_id=None,
    )

    if (
        "salvage_value" in data
        and data["salvage_value"] is not None
        and data["salvage_value"] > asset.purchase_cost
    ):
        raise ValidationDomainError("Salvage value cannot exceed purchase cost")

    for field, value in data.items():
        setattr(asset, field, value)

    record_audit_log(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        actor_email=actor_email,
        action="asset.updated",
        entity_type="asset",
        entity_id=str(asset.id),
        summary=f"Updated asset {asset.asset_tag}",
        changes={k: str(v) for k, v in data.items()},
    )
    db.commit()
    db.refresh(asset)
    return asset
