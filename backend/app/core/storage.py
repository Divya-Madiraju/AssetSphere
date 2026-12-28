"""Secure tenant-scoped local file storage with path traversal and MIME guards."""

import hashlib
import re
import uuid
from dataclasses import dataclass
from pathlib import Path

from app.core.config import get_settings
from app.core.exceptions import BadRequestError, NotFoundError

ALLOWED_EXTENSIONS: frozenset[str] = frozenset(
    {".pdf", ".png", ".jpg", ".jpeg", ".webp", ".csv", ".xlsx", ".docx", ".txt"}
)

ALLOWED_MIME_TYPES: frozenset[str] = frozenset(
    {
        "application/pdf",
        "image/png",
        "image/jpeg",
        "image/webp",
        "text/csv",
        "application/csv",
        "application/vnd.ms-excel",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "text/plain",
        "application/octet-stream",
    }
)

_FILENAME_SAFE_RE = re.compile(r"[^A-Za-z0-9._-]+")


@dataclass(frozen=True)
class StoredFileResult:
    """Metadata produced after securely persisting an uploaded payload."""

    storage_key: str
    original_filename: str
    content_type: str
    size_bytes: int
    sha256: str


def sanitize_filename(filename: str) -> str:
    """Strip directory components and unsafe characters from user-supplied filenames."""
    base = Path(filename or "upload.bin").name
    cleaned = _FILENAME_SAFE_RE.sub("_", base).strip("._")
    return cleaned[:120] or "upload.bin"


def resolve_storage_path(storage_key: str, *, root: Path | None = None) -> Path:
    """Resolve a storage key strictly inside the configured upload root."""
    base_root = (root or get_settings().upload_path).resolve()
    candidate = (base_root / storage_key).resolve()
    try:
        candidate.relative_to(base_root)
    except ValueError as exc:
        raise BadRequestError("Invalid file storage path") from exc
    return candidate


def save_tenant_file(
    *,
    organization_id: uuid.UUID,
    filename: str,
    content_type: str | None,
    data: bytes,
    root: Path | None = None,
) -> StoredFileResult:
    """Validate and save bytes to a tenant-partitioned UUID key."""
    settings = get_settings()
    if not data:
        raise BadRequestError("Uploaded file is empty")
    if len(data) > settings.max_upload_bytes:
        raise BadRequestError(
            f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB"
        )

    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise BadRequestError(f"Unsupported file extension: {ext or 'none'}")

    normalized_mime = (content_type or "application/octet-stream").split(";")[0].strip().lower()
    if normalized_mime not in ALLOWED_MIME_TYPES:
        raise BadRequestError(f"Unsupported file content type: {normalized_mime}")

    base_root = (root or settings.upload_path).resolve()
    storage_key = f"{organization_id}/{uuid.uuid4().hex}{ext}"
    destination = resolve_storage_path(storage_key, root=base_root)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(data)

    digest = hashlib.sha256(data).hexdigest()
    return StoredFileResult(
        storage_key=storage_key,
        original_filename=safe_name,
        content_type=normalized_mime,
        size_bytes=len(data),
        sha256=digest,
    )


def read_tenant_file(storage_key: str, *, root: Path | None = None) -> bytes:
    """Read persisted bytes for a verified storage key."""
    target = resolve_storage_path(storage_key, root=root)
    if not target.is_file():
        raise NotFoundError("Stored attachment file not found")
    return target.read_bytes()


def delete_tenant_file(storage_key: str, *, root: Path | None = None) -> None:
    """Delete a persisted file if present on disk."""
    target = resolve_storage_path(storage_key, root=root)
    if target.is_file():
        target.unlink()
