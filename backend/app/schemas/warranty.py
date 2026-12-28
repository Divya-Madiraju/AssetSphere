"""Pydantic schemas for asset warranties, vendor contracts, renewals, and claims."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

WarrantyType = Literal["manufacturer", "extended", "service_plan"]
ContractType = Literal["sla", "maintenance", "lease", "support"]
ClaimStatus = Literal[
    "submitted",
    "under_review",
    "approved",
    "repaired_replaced",
    "rejected",
    "closed",
]


class WarrantyCreate(BaseModel):
    """Register an asset warranty."""

    asset_id: uuid.UUID
    vendor_id: uuid.UUID | None = None
    provider_name: str = Field(min_length=2, max_length=180)
    warranty_type: WarrantyType = "manufacturer"
    policy_number: str | None = Field(default=None, max_length=80)
    start_date: date
    end_date: date
    coverage_details: str | None = None


class WarrantyResponse(BaseModel):
    """Serialized warranty DTO."""

    id: uuid.UUID
    organization_id: uuid.UUID
    asset_id: uuid.UUID
    vendor_id: uuid.UUID | None
    provider_name: str
    warranty_type: str
    policy_number: str | None
    start_date: date
    end_date: date
    coverage_details: str | None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class VendorContractCreate(BaseModel):
    """Create a vendor service contract or SLA."""

    contract_number: str | None = Field(default=None, max_length=64)
    vendor_id: uuid.UUID
    title: str = Field(min_length=2, max_length=180)
    contract_type: ContractType = "sla"
    start_date: date
    end_date: date
    annual_value: Decimal = Field(default=Decimal("0.00"), ge=0)
    auto_renew: bool = False
    renewal_notice_days: int = Field(default=30, ge=0, le=365)
    terms_summary: str | None = None


class ContractRenewRequest(BaseModel):
    """Renew an existing vendor contract for a new term."""

    new_start_date: date
    new_end_date: date
    annual_value: Decimal | None = Field(default=None, ge=0)
    notes: str | None = None


class VendorContractResponse(BaseModel):
    """Serialized vendor contract DTO."""

    id: uuid.UUID
    organization_id: uuid.UUID
    contract_number: str
    vendor_id: uuid.UUID
    title: str
    contract_type: str
    start_date: date
    end_date: date
    annual_value: Decimal
    auto_renew: bool
    renewal_notice_days: int
    status: str
    terms_summary: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class WarrantyClaimCreate(BaseModel):
    """Submit a claim against an asset warranty."""

    warranty_id: uuid.UUID
    issue_description: str = Field(min_length=5, max_length=2000)
    claim_date: date
    claimed_amount: Decimal = Field(default=Decimal("0.00"), ge=0)


class WarrantyClaimUpdate(BaseModel):
    """Update warranty claim adjudication status and recovered cost."""

    status: ClaimStatus
    recovered_amount: Decimal | None = Field(default=None, ge=0)
    resolution_notes: str | None = Field(default=None, max_length=2000)


class WarrantyClaimResponse(BaseModel):
    """Serialized warranty claim DTO."""

    id: uuid.UUID
    organization_id: uuid.UUID
    claim_number: str
    warranty_id: uuid.UUID
    asset_id: uuid.UUID
    submitted_by_id: uuid.UUID | None
    issue_description: str
    claim_date: date
    status: str
    claimed_amount: Decimal
    recovered_amount: Decimal
    resolution_notes: str | None
    resolved_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class WarrantySummaryResponse(BaseModel):
    """Warranty and contract expiration dashboard metrics."""

    total_warranties: int
    active_warranties: int
    expiring_soon_warranties: int
    expired_warranties: int
    total_contracts: int
    expiring_soon_contracts: int
    open_claims: int
    total_recovered_amount: Decimal
