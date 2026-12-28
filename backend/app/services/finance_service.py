"""Financial depreciation ledger posting, disposal accounting, and valuation service."""

import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.core.pagination import paginate_model
from app.core.tenancy import get_scoped_record
from app.models.asset import Asset, AssetAssignment, AssetLifecycleEvent
from app.models.base import utc_now
from app.models.finance import AssetDisposal, DepreciationEntry
from app.schemas.finance import (
    AssetDisposeRequest,
    DepreciationSchedulePointResponse,
    DisposalPreviewResponse,
    FinancePortfolioSummary,
    RunDepreciationResponse,
)
from app.services.audit_service import record_audit_log
from app.services.depreciation_engine import (
    compute_depreciation_schedule,
    compute_disposal_gain_loss,
)


def get_asset_depreciation_schedule(
    db: Session,
    *,
    organization_id: uuid.UUID,
    asset_id: uuid.UUID,
) -> list[DepreciationSchedulePointResponse]:
    """Compute full depreciation schedule for an asset and annotate posted periods."""
    asset = get_scoped_record(db, Asset, asset_id, organization_id, resource_name="Asset")
    start_date = asset.in_service_date or asset.purchase_date or asset.created_at.date()
    points = compute_depreciation_schedule(
        acquisition_cost=asset.purchase_cost,
        salvage_value=asset.salvage_value,
        useful_life_months=asset.useful_life_months,
        method=asset.depreciation_method,
        start_date=start_date,
        declining_factor=asset.declining_factor,
    )
    posted_dates = {
        dt
        for dt in db.scalars(
            select(DepreciationEntry.period_date).where(
                DepreciationEntry.organization_id == organization_id,
                DepreciationEntry.asset_id == asset.id,
            )
        ).all()
    }
    return [
        DepreciationSchedulePointResponse(
            period_index=pt.period_index,
            period_date=pt.period_date,
            opening_book_value=pt.opening_book_value,
            depreciation_expense=pt.depreciation_expense,
            accumulated_depreciation=pt.accumulated_depreciation,
            closing_book_value=pt.closing_book_value,
            is_posted=pt.period_date in posted_dates,
        )
        for pt in points
    ]


def run_depreciation_posting(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    actor_email: str | None,
    through_date: date,
) -> RunDepreciationResponse:
    """Post all unposted depreciation periods up to through_date across active assets."""
    assets = list(
        db.scalars(
            select(Asset).where(
                Asset.organization_id == organization_id,
                Asset.status.notin_(["draft", "disposed"]),
                Asset.purchase_cost > Decimal("0.00"),
            )
        ).all()
    )

    assets_processed = 0
    entries_posted = 0
    total_expense = Decimal("0.00")

    for asset in assets:
        start_date = asset.in_service_date or asset.purchase_date or asset.created_at.date()
        if start_date > through_date:
            continue
        assets_processed += 1

        schedule = compute_depreciation_schedule(
            acquisition_cost=asset.purchase_cost,
            salvage_value=asset.salvage_value,
            useful_life_months=asset.useful_life_months,
            method=asset.depreciation_method,
            start_date=start_date,
            declining_factor=asset.declining_factor,
        )
        existing_dates = set(
            db.scalars(
                select(DepreciationEntry.period_date).where(
                    DepreciationEntry.organization_id == organization_id,
                    DepreciationEntry.asset_id == asset.id,
                )
            ).all()
        )

        latest_accum = asset.accumulated_depreciation
        latest_book = asset.current_book_value

        for pt in schedule:
            if pt.period_date > through_date or pt.period_date in existing_dates:
                continue
            entry = DepreciationEntry(
                organization_id=organization_id,
                asset_id=asset.id,
                period_date=pt.period_date,
                period_index=pt.period_index,
                method=asset.depreciation_method,
                opening_book_value=pt.opening_book_value,
                depreciation_expense=pt.depreciation_expense,
                accumulated_depreciation=pt.accumulated_depreciation,
                closing_book_value=pt.closing_book_value,
                posted_by_id=actor_user_id,
            )
            db.add(entry)
            entries_posted += 1
            total_expense += pt.depreciation_expense
            latest_accum = pt.accumulated_depreciation
            latest_book = pt.closing_book_value

        asset.accumulated_depreciation = latest_accum
        asset.current_book_value = latest_book

    if entries_posted > 0:
        record_audit_log(
            db,
            organization_id=organization_id,
            actor_user_id=actor_user_id,
            actor_email=actor_email,
            action="finance.depreciation_run",
            entity_type="organization",
            entity_id=str(organization_id),
            summary=f"Posted {entries_posted} depreciation entries through {through_date}",
            changes={"entries_posted": entries_posted, "total_expense": str(total_expense)},
        )
    db.commit()
    return RunDepreciationResponse(
        assets_processed=assets_processed,
        entries_posted=entries_posted,
        total_expense_posted=total_expense,
    )


def list_depreciation_entries(
    db: Session,
    *,
    organization_id: uuid.UUID,
    asset_id: uuid.UUID | None = None,
    page: int = 1,
    page_size: int = 50,
) -> tuple[list[DepreciationEntry], int]:
    """List persisted depreciation ledger entries."""
    stmt = (
        select(DepreciationEntry)
        .where(DepreciationEntry.organization_id == organization_id)
        .order_by(DepreciationEntry.period_date.desc(), DepreciationEntry.period_index.desc())
    )
    if asset_id is not None:
        stmt = stmt.where(DepreciationEntry.asset_id == asset_id)
    return paginate_model(db, stmt, DepreciationEntry, page=page, page_size=page_size)


def preview_asset_disposal(
    db: Session,
    *,
    organization_id: uuid.UUID,
    asset_id: uuid.UUID,
    proceeds: Decimal,
) -> DisposalPreviewResponse:
    """Preview net book value and gain/loss for an asset disposal."""
    asset = get_scoped_record(db, Asset, asset_id, organization_id, resource_name="Asset")
    calc = compute_disposal_gain_loss(
        acquisition_cost=asset.purchase_cost,
        accumulated_depreciation=asset.accumulated_depreciation,
        disposal_proceeds=proceeds,
    )
    return DisposalPreviewResponse(
        asset_id=asset.id,
        asset_tag=asset.asset_tag,
        acquisition_cost=calc.acquisition_cost,
        accumulated_depreciation=calc.accumulated_depreciation,
        net_book_value=calc.net_book_value,
        disposal_proceeds=calc.disposal_proceeds,
        gain_or_loss=calc.gain_or_loss,
    )


def dispose_asset(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    actor_email: str | None,
    asset_id: uuid.UUID,
    payload: AssetDisposeRequest,
) -> AssetDisposal:
    """Execute asset disposal, compute financial gain/loss, and mark asset disposed."""
    asset = get_scoped_record(db, Asset, asset_id, organization_id, resource_name="Asset")
    if asset.status == "disposed" or db.scalars(
        select(AssetDisposal.id).where(AssetDisposal.asset_id == asset.id)
    ).first():
        raise ConflictError("Asset has already been disposed")

    calc = compute_disposal_gain_loss(
        acquisition_cost=asset.purchase_cost,
        accumulated_depreciation=asset.accumulated_depreciation,
        disposal_proceeds=payload.proceeds,
    )

    now = utc_now()
    open_assignment = db.scalars(
        select(AssetAssignment).where(
            AssetAssignment.organization_id == organization_id,
            AssetAssignment.asset_id == asset.id,
            AssetAssignment.checked_in_at.is_(None),
        )
    ).first()
    if open_assignment is not None:
        open_assignment.checked_in_at = now
        open_assignment.checkin_condition = asset.condition

    disposal = AssetDisposal(
        organization_id=organization_id,
        asset_id=asset.id,
        disposal_method=payload.disposal_method,
        disposal_date=payload.disposal_date,
        acquisition_cost=calc.acquisition_cost,
        accumulated_depreciation=calc.accumulated_depreciation,
        net_book_value=calc.net_book_value,
        proceeds=calc.disposal_proceeds,
        gain_or_loss=calc.gain_or_loss,
        approved_by_id=actor_user_id,
        notes=payload.notes,
    )
    db.add(disposal)

    asset.custodian_user_id = None
    asset.status = "disposed"
    asset.disposed_at = now
    asset.disposal_method = payload.disposal_method
    asset.disposal_proceeds = calc.disposal_proceeds
    asset.current_book_value = Decimal("0.00")

    db.add(
        AssetLifecycleEvent(
            organization_id=organization_id,
            asset_id=asset.id,
            actor_user_id=actor_user_id,
            event_type="disposed",
            title=f"Asset disposed via {payload.disposal_method}",
            description=payload.notes,
            details_json={
                "proceeds": str(calc.disposal_proceeds),
                "net_book_value": str(calc.net_book_value),
                "gain_or_loss": str(calc.gain_or_loss),
            },
            occurred_at=now,
        )
    )
    record_audit_log(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        actor_email=actor_email,
        action="asset.disposed",
        entity_type="asset",
        entity_id=str(asset.id),
        summary=(
            f"Disposed asset {asset.asset_tag} ({payload.disposal_method}), "
            f"gain/loss: {calc.gain_or_loss}"
        ),
        changes={
            "method": payload.disposal_method,
            "proceeds": str(calc.disposal_proceeds),
            "gain_or_loss": str(calc.gain_or_loss),
        },
    )
    db.commit()
    db.refresh(disposal)
    return disposal


def list_disposals(
    db: Session,
    *,
    organization_id: uuid.UUID,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[AssetDisposal], int]:
    """List asset disposals within an organization."""
    stmt = (
        select(AssetDisposal)
        .where(AssetDisposal.organization_id == organization_id)
        .order_by(AssetDisposal.disposal_date.desc())
    )
    return paginate_model(db, stmt, AssetDisposal, page=page, page_size=page_size)


def get_finance_summary(db: Session, *, organization_id: uuid.UUID) -> FinancePortfolioSummary:
    """Aggregate portfolio valuation, depreciation, and disposal financial metrics."""
    assets = list(db.scalars(select(Asset).where(Asset.organization_id == organization_id)).all())
    disposals = list(
        db.scalars(
            select(AssetDisposal).where(AssetDisposal.organization_id == organization_id)
        ).all()
    )
    active = [a for a in assets if a.status != "disposed"]
    disposed_count = sum(1 for a in assets if a.status == "disposed")
    return FinancePortfolioSummary(
        active_asset_count=len(active),
        disposed_asset_count=disposed_count,
        total_acquisition_cost=sum((a.purchase_cost for a in active), Decimal("0.00")),
        total_accumulated_depreciation=sum(
            (a.accumulated_depreciation for a in active), Decimal("0.00")
        ),
        total_net_book_value=sum((a.current_book_value for a in active), Decimal("0.00")),
        total_disposal_proceeds=sum((d.proceeds for d in disposals), Decimal("0.00")),
        net_disposal_gain_loss=sum((d.gain_or_loss for d in disposals), Decimal("0.00")),
    )
