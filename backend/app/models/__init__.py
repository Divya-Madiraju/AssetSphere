"""SQLAlchemy ORM models registry."""

from app.models.asset import Asset, AssetAssignment, AssetLifecycleEvent, AssetTransfer
from app.models.audit import AuditLog, Notification
from app.models.base import TenantMixin, TimestampMixin, UUIDMixin, utc_now
from app.models.file_attachment import FileAttachment
from app.models.finance import AssetDisposal, DepreciationEntry
from app.models.inspection import (
    CorrectiveAction,
    Inspection,
    InspectionResult,
    InspectionTemplate,
    InspectionTemplateItem,
)
from app.models.maintenance import MaintenanceLog, MaintenanceSchedule, WorkOrder
from app.models.organization import Organization
from app.models.procurement import (
    GoodsReceipt,
    ProcurementBudget,
    PurchaseOrder,
    PurchaseOrderItem,
    PurchaseRequisition,
    RequisitionItem,
    Vendor,
)
from app.models.structure import AssetCategory, Department, Location
from app.models.user import DashboardPreference, RefreshToken, User
from app.models.warranty import VendorContract, Warranty, WarrantyClaim

__all__ = [
    "Asset",
    "AssetAssignment",
    "AssetCategory",
    "AssetDisposal",
    "AssetLifecycleEvent",
    "AssetTransfer",
    "AuditLog",
    "CorrectiveAction",
    "DashboardPreference",
    "Department",
    "DepreciationEntry",
    "FileAttachment",
    "GoodsReceipt",
    "Inspection",
    "InspectionResult",
    "InspectionTemplate",
    "InspectionTemplateItem",
    "Location",
    "MaintenanceLog",
    "MaintenanceSchedule",
    "Notification",
    "Organization",
    "ProcurementBudget",
    "PurchaseOrder",
    "PurchaseOrderItem",
    "PurchaseRequisition",
    "RefreshToken",
    "RequisitionItem",
    "TenantMixin",
    "TimestampMixin",
    "UUIDMixin",
    "User",
    "Vendor",
    "VendorContract",
    "Warranty",
    "WarrantyClaim",
    "WorkOrder",
    "utc_now",
]
