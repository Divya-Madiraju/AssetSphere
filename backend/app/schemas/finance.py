"""Pydantic schemas for depreciation schedules, monthly postings, and asset disposals."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

DisposalMethod = Literal["sale", "scrap", "donate", "recycle", "write_off"]


class DepreciationSchedulePointResponse(BaseModel):
    """Projected monthly depreciation period."""

    period_index: int
    period_date: date
    opening_book_value: Decimal
    depreciation_expense: Decimal
    accumulated_depreciation: Decimal
    closing_book_value: Decimal
    is_posted: bool = False


class DepreciationEntryResponse(BaseModel):
    """Persisted depreciation ledger entry."""

    id: uuid.UUID
    asset_id: uuid.UUID
    period_date: date
    period_index: int
    method: str
    opening_book_value: Decimal
    depreciation_expense: Decimal
    accumulated_depreciation: Decimal
    closing_book_value: Decimal
    posted_by_id: uuid.UUID | None
    created_at: datetime

    model_config = {"from_attributes": True}


class RunDepreciationRequest(BaseModel):
    """Trigger depreciation ledger posting through a target period date."""

    through_date: date


class RunDepreciationResponse(BaseModel):
    """Summary of depreciation entries posted during a run."""

    assets_processed: int
    entries_posted: int
    total_expense_posted: Decimal


class DisposalPreviewResponse(BaseModel):
    """Preview of book value and gain/loss prior to asset disposal."""

    asset_id: uuid.UUID
    asset_tag: str
    acquisition_cost: Decimal
    accumulated_depreciation: Decimal
    net_book_value: Decimal
    disposal_proceeds: Decimal
    gain_or_loss: Decimal


class AssetDisposeRequest(BaseModel):
    """Record financial asset disposal and retire asset."""

    disposal_method: DisposalMethod
    disposal_date: date
    proceeds: Decimal = Field(default=Decimal("0.00"), ge=0)
    notes: str | None = Field(default=None, max_length=1000)


class AssetDisposalResponse(BaseModel):
    """Serialized financial disposal record."""

    id: uuid.UUID
    organization_id: uuid.UUID
    asset_id: uuid.UUID
    disposal_method: str
    disposal_date: date
    acquisition_cost: Decimal
    accumulated_depreciation: Decimal
    net_book_value: Decimal
    proceeds: Decimal
    gain_or_loss: Decimal
    approved_by_id: uuid.UUID | None
    notes: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class FinancePortfolioSummary(BaseModel):
    """Portfolio-wide asset valuation, depreciation, and disposal metrics."""

    active_asset_count: int
    disposed_asset_count: int
    total_acquisition_cost: Decimal
    total_accumulated_depreciation: Decimal
    total_net_book_value: Decimal
    total_disposal_proceeds: Decimal
    net_disposal_gain_loss: Decimal
