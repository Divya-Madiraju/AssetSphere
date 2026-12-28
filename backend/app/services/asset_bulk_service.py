"""Bulk CSV asset import and export service with row-level validation."""

import csv
import io
import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal, InvalidOperation

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError
from app.models.asset import Asset, AssetLifecycleEvent
from app.models.structure import AssetCategory, Department, Location
from app.services.audit_service import record_audit_log
from app.services.report_generators import export_csv_bytes


@dataclass(frozen=True)
class BulkRowError:
    """Validation or conflict error on an individual CSV row."""

    row_number: int
    asset_tag: str | None
    error: str


@dataclass(frozen=True)
class BulkImportSummary:
    """Result summary for CSV bulk asset ingestion."""

    created_count: int
    skipped_count: int
    created_tags: list[str]
    errors: list[BulkRowError]


def _next_auto_tag(db: Session, organization_id: uuid.UUID, seq_offset: int) -> str:
    year = datetime.now(UTC).year
    prefix = f"AST-{year}-"
    count = int(
        db.execute(
            select(func.count(Asset.id)).where(
                Asset.organization_id == organization_id,
                Asset.asset_tag.like(f"{prefix}%"),
            )
        ).scalar_one()
        or 0
    )
    seq = count + seq_offset + 1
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


def import_assets_csv(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    actor_email: str | None,
    csv_bytes: bytes,
) -> BulkImportSummary:
    """Parse and persist assets from a UTF-8 CSV file with code-based FK lookup."""
    try:
        decoded = csv_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise BadRequestError("CSV file must be UTF-8 encoded") from exc

    reader = csv.DictReader(io.StringIO(decoded))
    if not reader.fieldnames or "name" not in {f.strip().lower() for f in reader.fieldnames}:
        raise BadRequestError("CSV header must include at least a 'name' column")

    categories = {
        c.code.upper(): c
        for c in db.scalars(
            select(AssetCategory).where(AssetCategory.organization_id == organization_id)
        ).all()
    }
    departments = {
        d.code.upper(): d
        for d in db.scalars(
            select(Department).where(Department.organization_id == organization_id)
        ).all()
    }
    locations = {
        loc.code.upper(): loc
        for loc in db.scalars(
            select(Location).where(Location.organization_id == organization_id)
        ).all()
    }

    created_tags: list[str] = []
    errors: list[BulkRowError] = []
    seen_tags: set[str] = set()

    for idx, raw_row in enumerate(reader, start=2):
        row = {k.strip().lower(): (v.strip() if v else "") for k, v in raw_row.items() if k}
        name = row.get("name", "")
        raw_tag = row.get("asset_tag", "").upper()
        if not name:
            errors.append(
                BulkRowError(row_number=idx, asset_tag=raw_tag or None, error="Missing asset name")
            )
            continue

        tag = raw_tag or _next_auto_tag(db, organization_id, len(created_tags))
        if tag in seen_tags or db.scalars(
            select(Asset.id).where(Asset.organization_id == organization_id, Asset.asset_tag == tag)
        ).first():
            errors.append(
                BulkRowError(
                    row_number=idx,
                    asset_tag=tag,
                    error=f"Duplicate asset_tag '{tag}'",
                )
            )
            continue

        cost = Decimal("0.00")
        if row.get("purchase_cost"):
            try:
                cost = Decimal(row["purchase_cost"])
                if cost < Decimal("0"):
                    raise ValueError("negative")
            except (InvalidOperation, ValueError):
                errors.append(
                    BulkRowError(row_number=idx, asset_tag=tag, error="Invalid purchase_cost")
                )
                continue

        cat_code = row.get("category_code", "").upper()
        dept_code = row.get("department_code", "").upper()
        loc_code = row.get("location_code", "").upper()

        cat = categories.get(cat_code) if cat_code else None
        dept = departments.get(dept_code) if dept_code else None
        loc = locations.get(loc_code) if loc_code else None

        if cat_code and cat is None:
            errors.append(
                BulkRowError(
                    row_number=idx,
                    asset_tag=tag,
                    error=f"Unknown category_code '{cat_code}'",
                )
            )
            continue

        purchase_dt: date | None = None
        if row.get("purchase_date"):
            try:
                purchase_dt = date.fromisoformat(row["purchase_date"])
            except ValueError:
                errors.append(
                    BulkRowError(
                        row_number=idx,
                        asset_tag=tag,
                        error="Invalid purchase_date (use YYYY-MM-DD)",
                    )
                )
                continue

        asset = Asset(
            organization_id=organization_id,
            asset_tag=tag,
            serial_number=row.get("serial_number") or None,
            name=name[:180],
            category_id=cat.id if cat else None,
            department_id=dept.id if dept else None,
            location_id=loc.id if loc else None,
            status=row.get("status") or "in_stock",
            condition=row.get("condition") or "good",
            manufacturer=row.get("manufacturer") or None,
            model_name=row.get("model_name") or None,
            purchase_date=purchase_dt,
            in_service_date=purchase_dt,
            purchase_cost=cost,
            salvage_value=(
                (cost * cat.default_salvage_percent / Decimal("100")).quantize(Decimal("0.01"))
                if cat
                else Decimal("0.00")
            ),
            useful_life_months=cat.default_useful_life_months if cat else 60,
            depreciation_method=cat.default_depreciation_method if cat else "straight_line",
            current_book_value=cost,
            qr_payload=f"assetsphere://asset/{tag}",
            barcode_value=tag,
        )
        db.add(asset)
        db.flush()
        db.add(
            AssetLifecycleEvent(
                organization_id=organization_id,
                asset_id=asset.id,
                actor_user_id=actor_user_id,
                event_type="imported",
                title=f"Bulk imported {tag}",
                details_json={"row": idx},
            )
        )
        seen_tags.add(tag)
        created_tags.append(tag)

    if created_tags:
        record_audit_log(
            db,
            organization_id=organization_id,
            actor_user_id=actor_user_id,
            actor_email=actor_email,
            action="asset.bulk_imported",
            entity_type="asset",
            entity_id=None,
            summary=f"Bulk imported {len(created_tags)} assets via CSV",
            changes={"created_count": len(created_tags), "skipped_count": len(errors)},
        )
        db.commit()

    return BulkImportSummary(
        created_count=len(created_tags),
        skipped_count=len(errors),
        created_tags=created_tags,
        errors=errors,
    )


def export_assets_csv(db: Session, *, organization_id: uuid.UUID) -> bytes:
    """Export all tenant assets to UTF-8 CSV bytes."""
    assets = list(
        db.scalars(
            select(Asset)
            .where(Asset.organization_id == organization_id)
            .order_by(Asset.asset_tag.asc())
        ).all()
    )
    headers = [
        "asset_tag",
        "name",
        "serial_number",
        "status",
        "condition",
        "manufacturer",
        "model_name",
        "purchase_date",
        "purchase_cost",
        "accumulated_depreciation",
        "current_book_value",
    ]
    rows = [
        [
            a.asset_tag,
            a.name,
            a.serial_number or "",
            a.status,
            a.condition,
            a.manufacturer or "",
            a.model_name or "",
            a.purchase_date.isoformat() if a.purchase_date else "",
            str(a.purchase_cost),
            str(a.accumulated_depreciation),
            str(a.current_book_value),
        ]
        for a in assets
    ]
    return export_csv_bytes(headers, rows)
