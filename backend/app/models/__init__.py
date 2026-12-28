"""SQLAlchemy ORM models registry."""

from app.models.asset import Asset, AssetAssignment, AssetLifecycleEvent, AssetTransfer
from app.models.audit import AuditLog, Notification
from app.models.base import TenantMixin, TimestampMixin, UUIDMixin, utc_now
from app.models.file_attachment import FileAttachment
from app.models.organization import Organization
from app.models.structure import AssetCategory, Department, Location
from app.models.user import DashboardPreference, RefreshToken, User

__all__ = [
    "Asset",
    "AssetAssignment",
    "AssetCategory",
    "AssetLifecycleEvent",
    "AssetTransfer",
    "AuditLog",
    "DashboardPreference",
    "Department",
    "FileAttachment",
    "Location",
    "Notification",
    "Organization",
    "RefreshToken",
    "TenantMixin",
    "TimestampMixin",
    "UUIDMixin",
    "User",
    "utc_now",
]
