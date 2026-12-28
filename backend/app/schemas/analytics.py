"""Pydantic schemas for enterprise multi-module analytics dashboards."""

from decimal import Decimal

from pydantic import BaseModel


class BreakdownItem(BaseModel):
    """Category/location/department/status grouped count and value."""

    label: str
    count: int
    total_cost: Decimal
    net_book_value: Decimal


class MonthlyTrendPoint(BaseModel):
    """Monthly time-series aggregation point for Recharts visualizations."""

    month: str
    depreciation_expense: Decimal
    maintenance_cost: Decimal
    downtime_hours: Decimal
    procurement_spend: Decimal


class UtilizationMetrics(BaseModel):
    """Asset fleet utilization and operational availability KPIs."""

    total_assets: int
    assigned_count: int
    in_stock_count: int
    in_maintenance_count: int
    retired_or_disposed_count: int
    utilization_rate_pct: Decimal
    availability_rate_pct: Decimal


class ProcurementAnalyticsSummary(BaseModel):
    """Budget vs committed vs actual procurement expenditure summary."""

    total_allocated: Decimal
    total_committed: Decimal
    total_spent: Decimal
    total_po_count: int
    open_po_count: int


class EnterpriseAnalyticsResponse(BaseModel):
    """Comprehensive cross-module KPIs, breakdowns, and time-series trends."""

    total_asset_count: int
    total_acquisition_cost: Decimal
    total_accumulated_depreciation: Decimal
    total_net_book_value: Decimal
    total_maintenance_cost: Decimal
    total_downtime_hours: Decimal
    utilization: UtilizationMetrics
    procurement: ProcurementAnalyticsSummary
    by_category: list[BreakdownItem]
    by_location: list[BreakdownItem]
    by_department: list[BreakdownItem]
    by_status: list[BreakdownItem]
    monthly_trends: list[MonthlyTrendPoint]
