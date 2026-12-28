"""Enterprise cross-module analytics aggregation service."""

import uuid
from collections import defaultdict
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.asset import Asset
from app.models.finance import DepreciationEntry
from app.models.maintenance import WorkOrder
from app.models.procurement import ProcurementBudget, PurchaseOrder
from app.models.structure import AssetCategory, Department, Location
from app.schemas.analytics import (
    BreakdownItem,
    EnterpriseAnalyticsResponse,
    MonthlyTrendPoint,
    ProcurementAnalyticsSummary,
    UtilizationMetrics,
)


def _group_assets(
    assets: list[Asset],
    labels: dict[uuid.UUID, str],
    attr: str,
    *,
    fallback: str = "Unassigned",
) -> list[BreakdownItem]:
    buckets: dict[str, list[Asset]] = defaultdict(list)
    for asset in assets:
        key_id = getattr(asset, attr)
        label = labels.get(key_id, fallback) if key_id is not None else fallback
        buckets[label].append(asset)
    result = [
        BreakdownItem(
            label=label,
            count=len(group),
            total_cost=sum((a.purchase_cost for a in group), Decimal("0.00")),
            net_book_value=sum((a.current_book_value for a in group), Decimal("0.00")),
        )
        for label, group in buckets.items()
    ]
    return sorted(result, key=lambda item: item.total_cost, reverse=True)


def get_enterprise_analytics(
    db: Session,
    *,
    organization_id: uuid.UUID,
) -> EnterpriseAnalyticsResponse:
    """Compute portfolio valuation, breakdowns, utilization, and monthly trends."""
    assets = list(db.scalars(select(Asset).where(Asset.organization_id == organization_id)).all())
    categories = {
        c.id: c.name
        for c in db.scalars(
            select(AssetCategory).where(AssetCategory.organization_id == organization_id)
        ).all()
    }
    locations = {
        loc.id: loc.name
        for loc in db.scalars(
            select(Location).where(Location.organization_id == organization_id)
        ).all()
    }
    departments = {
        d.id: d.name
        for d in db.scalars(
            select(Department).where(Department.organization_id == organization_id)
        ).all()
    }
    work_orders = list(
        db.scalars(select(WorkOrder).where(WorkOrder.organization_id == organization_id)).all()
    )
    dep_entries = list(
        db.scalars(
            select(DepreciationEntry).where(DepreciationEntry.organization_id == organization_id)
        ).all()
    )
    budgets = list(
        db.scalars(
            select(ProcurementBudget).where(ProcurementBudget.organization_id == organization_id)
        ).all()
    )
    pos = list(
        db.scalars(
            select(PurchaseOrder).where(PurchaseOrder.organization_id == organization_id)
        ).all()
    )

    active_assets = [a for a in assets if a.status not in {"retired", "disposed", "lost"}]
    assigned_count = sum(1 for a in assets if a.status == "assigned")
    in_stock_count = sum(1 for a in assets if a.status == "in_stock")
    in_maint_count = sum(1 for a in assets if a.status == "in_maintenance")
    retired_count = sum(1 for a in assets if a.status in {"retired", "disposed", "lost"})

    active_denom = len(active_assets)
    utilization_pct = (
        (Decimal(assigned_count) * Decimal("100") / Decimal(active_denom)).quantize(Decimal("0.01"))
        if active_denom > 0
        else Decimal("0.00")
    )
    available_count = assigned_count + in_stock_count
    availability_pct = (
        (Decimal(available_count) * Decimal("100") / Decimal(active_denom)).quantize(
            Decimal("0.01")
        )
        if active_denom > 0
        else Decimal("0.00")
    )

    status_buckets: dict[str, list[Asset]] = defaultdict(list)
    for asset in assets:
        status_buckets[asset.status].append(asset)
    by_status = [
        BreakdownItem(
            label=st,
            count=len(group),
            total_cost=sum((a.purchase_cost for a in group), Decimal("0.00")),
            net_book_value=sum((a.current_book_value for a in group), Decimal("0.00")),
        )
        for st, group in sorted(status_buckets.items())
    ]

    monthly: dict[str, dict[str, Decimal]] = defaultdict(
        lambda: {
            "depreciation": Decimal("0.00"),
            "maintenance": Decimal("0.00"),
            "downtime": Decimal("0.00"),
            "procurement": Decimal("0.00"),
        }
    )
    for dep in dep_entries:
        ym = dep.period_date.strftime("%Y-%m")
        monthly[ym]["depreciation"] += dep.depreciation_expense
    for wo in work_orders:
        dt = (
            wo.completed_at.date()
            if wo.completed_at
            else (wo.scheduled_date or wo.created_at.date())
        )
        ym = dt.strftime("%Y-%m")
        monthly[ym]["maintenance"] += wo.total_cost
        monthly[ym]["downtime"] += wo.downtime_hours
    for po in pos:
        ym = po.order_date.strftime("%Y-%m")
        monthly[ym]["procurement"] += po.total_amount

    trends = [
        MonthlyTrendPoint(
            month=ym,
            depreciation_expense=vals["depreciation"],
            maintenance_cost=vals["maintenance"],
            downtime_hours=vals["downtime"],
            procurement_spend=vals["procurement"],
        )
        for ym, vals in sorted(monthly.items())
    ]

    return EnterpriseAnalyticsResponse(
        total_asset_count=len(assets),
        total_acquisition_cost=sum((a.purchase_cost for a in assets), Decimal("0.00")),
        total_accumulated_depreciation=sum(
            (a.accumulated_depreciation for a in assets), Decimal("0.00")
        ),
        total_net_book_value=sum((a.current_book_value for a in assets), Decimal("0.00")),
        total_maintenance_cost=sum((w.total_cost for w in work_orders), Decimal("0.00")),
        total_downtime_hours=sum((w.downtime_hours for w in work_orders), Decimal("0.00")),
        utilization=UtilizationMetrics(
            total_assets=len(assets),
            assigned_count=assigned_count,
            in_stock_count=in_stock_count,
            in_maintenance_count=in_maint_count,
            retired_or_disposed_count=retired_count,
            utilization_rate_pct=utilization_pct,
            availability_rate_pct=availability_pct,
        ),
        procurement=ProcurementAnalyticsSummary(
            total_allocated=sum((b.allocated_amount for b in budgets), Decimal("0.00")),
            total_committed=sum((b.committed_amount for b in budgets), Decimal("0.00")),
            total_spent=sum((b.spent_amount for b in budgets), Decimal("0.00")),
            total_po_count=len(pos),
            open_po_count=sum(
                1 for po in pos if po.status in {"draft", "issued", "partially_received"}
            ),
        ),
        by_category=_group_assets(assets, categories, "category_id", fallback="Uncategorized"),
        by_location=_group_assets(assets, locations, "location_id", fallback="Unassigned"),
        by_department=_group_assets(assets, departments, "department_id", fallback="Unassigned"),
        by_status=by_status,
        monthly_trends=trends,
    )
