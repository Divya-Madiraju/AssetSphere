"""Pydantic schemas for vendors, procurement budgets, requisitions, POs, and goods receipts."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

RequisitionStatus = Literal[
    "draft",
    "submitted",
    "approved",
    "rejected",
    "converted_to_po",
    "cancelled",
]
PurchaseOrderStatus = Literal["draft", "issued", "partially_received", "received", "cancelled"]


class VendorCreate(BaseModel):
    """Create a vendor/supplier record."""

    code: str = Field(min_length=2, max_length=40)
    name: str = Field(min_length=2, max_length=180)
    contact_name: str | None = Field(default=None, max_length=120)
    email: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=40)
    address: str | None = Field(default=None, max_length=255)
    tax_id: str | None = Field(default=None, max_length=64)
    payment_terms: str | None = Field(default="Net 30", max_length=64)
    rating: Decimal | None = Field(default=None, ge=1, le=5)
    notes: str | None = None


class VendorUpdate(BaseModel):
    """Update vendor details."""

    name: str | None = Field(default=None, min_length=2, max_length=180)
    contact_name: str | None = Field(default=None, max_length=120)
    email: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=40)
    address: str | None = Field(default=None, max_length=255)
    payment_terms: str | None = Field(default=None, max_length=64)
    rating: Decimal | None = Field(default=None, ge=1, le=5)
    is_active: bool | None = None
    notes: str | None = None


class VendorResponse(BaseModel):
    """Serialized vendor DTO."""

    id: uuid.UUID
    organization_id: uuid.UUID
    code: str
    name: str
    contact_name: str | None
    email: str | None
    phone: str | None
    address: str | None
    tax_id: str | None
    payment_terms: str | None
    rating: Decimal | None
    is_active: bool
    notes: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class BudgetCreate(BaseModel):
    """Create a procurement budget."""

    fiscal_year: int = Field(ge=2020, le=2100)
    department_id: uuid.UUID | None = None
    name: str = Field(min_length=2, max_length=160)
    allocated_amount: Decimal = Field(gt=0)
    currency: str = Field(default="USD", min_length=3, max_length=10)


class BudgetUpdate(BaseModel):
    """Update allocated budget amount or name."""

    name: str | None = Field(default=None, min_length=2, max_length=160)
    allocated_amount: Decimal | None = Field(default=None, gt=0)


class BudgetResponse(BaseModel):
    """Serialized procurement budget with computed remaining headroom."""

    id: uuid.UUID
    organization_id: uuid.UUID
    fiscal_year: int
    department_id: uuid.UUID | None
    name: str
    allocated_amount: Decimal
    committed_amount: Decimal
    spent_amount: Decimal
    remaining_amount: Decimal
    currency: str
    created_at: datetime
    updated_at: datetime


class RequisitionLineInput(BaseModel):
    """Line item in a purchase requisition."""

    category_id: uuid.UUID | None = None
    item_name: str = Field(min_length=2, max_length=180)
    description: str | None = Field(default=None, max_length=500)
    quantity: int = Field(ge=1, le=10000)
    unit_price: Decimal = Field(ge=0)


class RequisitionCreate(BaseModel):
    """Create a purchase requisition."""

    title: str = Field(min_length=2, max_length=180)
    department_id: uuid.UUID | None = None
    budget_id: uuid.UUID | None = None
    priority: Literal["low", "medium", "high", "urgent"] = "medium"
    needed_by_date: date | None = None
    justification: str | None = None
    items: list[RequisitionLineInput] = Field(min_length=1)


class RequisitionDecisionRequest(BaseModel):
    """Approve or reject a submitted purchase requisition."""

    decision: Literal["approve", "reject"]
    reason: str | None = Field(default=None, max_length=1000)


class RequisitionItemResponse(BaseModel):
    """Serialized requisition line item."""

    id: uuid.UUID
    category_id: uuid.UUID | None
    item_name: str
    description: str | None
    quantity: int
    unit_price: Decimal
    line_total: Decimal

    model_config = {"from_attributes": True}


class RequisitionResponse(BaseModel):
    """Serialized purchase requisition."""

    id: uuid.UUID
    organization_id: uuid.UUID
    req_number: str
    title: str
    department_id: uuid.UUID | None
    budget_id: uuid.UUID | None
    requester_id: uuid.UUID | None
    approver_id: uuid.UUID | None
    status: str
    priority: str
    needed_by_date: date | None
    total_estimated_amount: Decimal
    justification: str | None
    rejection_reason: str | None
    submitted_at: datetime | None
    decided_at: datetime | None
    items: list[RequisitionItemResponse] = []
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PurchaseOrderCreate(BaseModel):
    """Create a purchase order directly or from an approved requisition."""

    vendor_id: uuid.UUID
    requisition_id: uuid.UUID | None = None
    budget_id: uuid.UUID | None = None
    order_date: date
    expected_delivery_date: date | None = None
    notes: str | None = None
    items: list[RequisitionLineInput] = Field(default_factory=list)


class PurchaseOrderItemResponse(BaseModel):
    """Serialized purchase order line item."""

    id: uuid.UUID
    category_id: uuid.UUID | None
    item_name: str
    description: str | None
    quantity_ordered: int
    quantity_received: int
    unit_price: Decimal
    line_total: Decimal

    model_config = {"from_attributes": True}


class PurchaseOrderResponse(BaseModel):
    """Serialized purchase order."""

    id: uuid.UUID
    organization_id: uuid.UUID
    po_number: str
    vendor_id: uuid.UUID
    requisition_id: uuid.UUID | None
    budget_id: uuid.UUID | None
    status: str
    order_date: date
    expected_delivery_date: date | None
    total_amount: Decimal
    notes: str | None
    items: list[PurchaseOrderItemResponse] = []
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class GoodsReceiptLineInput(BaseModel):
    """Quantity received for a specific PO line item."""

    po_item_id: uuid.UUID
    quantity_received: int = Field(ge=1)


class GoodsReceiptCreate(BaseModel):
    """Record delivery of goods against a purchase order and optionally commission assets."""

    location_id: uuid.UUID | None = None
    department_id: uuid.UUID | None = None
    commission_assets: bool = True
    notes: str | None = None
    lines: list[GoodsReceiptLineInput] = Field(min_length=1)


class GoodsReceiptResponse(BaseModel):
    """Serialized goods receipt."""

    id: uuid.UUID
    organization_id: uuid.UUID
    receipt_number: str
    purchase_order_id: uuid.UUID
    received_by_id: uuid.UUID | None
    received_at: datetime
    location_id: uuid.UUID | None
    notes: str | None
    commissioned_assets_count: int

    model_config = {"from_attributes": True}
