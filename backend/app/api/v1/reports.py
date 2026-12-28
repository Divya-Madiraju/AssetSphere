"""Exportable PDF, Excel (.xlsx), and CSV financial & operational reports."""

from typing import Any, Literal

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rbac import Permission
from app.core.tenancy import TenantContext, require_permission
from app.models.asset import Asset
from app.models.finance import DepreciationEntry
from app.models.maintenance import WorkOrder
from app.models.organization import Organization
from app.models.procurement import PurchaseOrder
from app.services.report_generators import (
    export_csv_bytes,
    export_excel_bytes,
    export_pdf_bytes,
)

router = APIRouter(prefix="/reports", tags=["Reports"])

ReportType = Literal["assets", "depreciation", "maintenance", "procurement"]
ExportFormat = Literal["pdf", "xlsx", "csv"]


def _build_report_dataset(
    db: Session,
    *,
    organization_id: Any,
    report_type: ReportType,
) -> tuple[str, list[str], list[list[Any]]]:
    if report_type == "assets":
        assets = list(
            db.scalars(
                select(Asset)
                .where(Asset.organization_id == organization_id)
                .order_by(Asset.asset_tag.asc())
            ).all()
        )
        return (
            "Asset Inventory & Valuation Report",
            [
                "Asset Tag",
                "Name",
                "Status",
                "Condition",
                "Purchase Cost",
                "Accum Depr",
                "Book Value",
            ],
            [
                [
                    a.asset_tag,
                    a.name,
                    a.status,
                    a.condition,
                    float(a.purchase_cost),
                    float(a.accumulated_depreciation),
                    float(a.current_book_value),
                ]
                for a in assets
            ],
        )

    if report_type == "depreciation":
        entries = list(
            db.scalars(
                select(DepreciationEntry)
                .where(DepreciationEntry.organization_id == organization_id)
                .order_by(DepreciationEntry.period_date.desc())
            ).all()
        )
        return (
            "Depreciation Ledger Schedule Report",
            [
                "Period Date",
                "Period #",
                "Method",
                "Opening BV",
                "Expense",
                "Accum Depr",
                "Closing BV",
            ],
            [
                [
                    e.period_date.isoformat(),
                    e.period_index,
                    e.method,
                    float(e.opening_book_value),
                    float(e.depreciation_expense),
                    float(e.accumulated_depreciation),
                    float(e.closing_book_value),
                ]
                for e in entries
            ],
        )

    if report_type == "maintenance":
        orders = list(
            db.scalars(
                select(WorkOrder)
                .where(WorkOrder.organization_id == organization_id)
                .order_by(WorkOrder.created_at.desc())
            ).all()
        )
        return (
            "Maintenance Expenditure & Downtime Report",
            ["Work Order #", "Title", "Type", "Priority", "Status", "Downtime (h)", "Total Cost"],
            [
                [
                    w.work_order_number,
                    w.title,
                    w.maintenance_type,
                    w.priority,
                    w.status,
                    float(w.downtime_hours),
                    float(w.total_cost),
                ]
                for w in orders
            ],
        )

    pos = list(
        db.scalars(
            select(PurchaseOrder)
            .where(PurchaseOrder.organization_id == organization_id)
            .order_by(PurchaseOrder.order_date.desc())
        ).all()
    )
    return (
        "Procurement Purchase Orders Report",
        ["PO Number", "Order Date", "Expected Delivery", "Status", "Total Amount"],
        [
            [
                p.po_number,
                p.order_date.isoformat(),
                p.expected_delivery_date.isoformat() if p.expected_delivery_date else "",
                p.status,
                float(p.total_amount),
            ]
            for p in pos
        ],
    )


@router.get("/{report_type}")
def export_report(
    report_type: ReportType,
    export_format: ExportFormat = Query(default="csv", alias="format"),
    ctx: TenantContext = Depends(require_permission(Permission.REPORTS_EXPORT)),
    db: Session = Depends(get_db),
) -> Response:
    """Download formatted PDF, Excel (.xlsx), or CSV reports for enterprise modules."""
    org = db.get(Organization, ctx.organization_id)
    org_name = org.name if org else "Organization"
    title, headers, rows = _build_report_dataset(
        db,
        organization_id=ctx.organization_id,
        report_type=report_type,
    )

    if export_format == "csv":
        content = export_csv_bytes(headers, rows)
        return Response(
            content=content,
            media_type="text/csv",
            headers={
                "Content-Disposition": f'attachment; filename="assetsphere-{report_type}.csv"'
            },
        )

    if export_format == "xlsx":
        content = export_excel_bytes(
            title=f"{org_name} — {title}",
            headers=headers,
            rows=rows,
            sheet_name=report_type.title(),
        )
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f'attachment; filename="assetsphere-{report_type}.xlsx"'
            },
        )

    content = export_pdf_bytes(
        title=title,
        subtitle=f"Organization: {org_name} | Records: {len(rows)}",
        headers=headers,
        rows=rows,
    )
    return Response(
        content=content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="assetsphere-{report_type}.pdf"'
        },
    )
