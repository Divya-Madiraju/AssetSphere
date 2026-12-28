"""Unit tests for secure tenant-scoped file storage and path traversal prevention."""

import uuid
from pathlib import Path

import pytest

from app.core.exceptions import BadRequestError, NotFoundError
from app.core.storage import (
    delete_tenant_file,
    read_tenant_file,
    resolve_storage_path,
    sanitize_filename,
    save_tenant_file,
)


def test_save_read_and_delete_tenant_file(tmp_path: Path) -> None:
    """Uploaded files persist under tenant-scoped UUID keys with SHA-256 checksums."""
    org_id = uuid.uuid4()
    payload = b"%PDF-1.4 sample invoice bytes"

    stored = save_tenant_file(
        organization_id=org_id,
        filename="../../evil/invoice (2026).pdf",
        content_type="application/pdf",
        data=payload,
        root=tmp_path,
    )

    assert stored.original_filename == "invoice_2026_.pdf"
    assert stored.storage_key.startswith(f"{org_id}/")
    assert stored.storage_key.endswith(".pdf")
    assert stored.size_bytes == len(payload)
    assert read_tenant_file(stored.storage_key, root=tmp_path) == payload

    delete_tenant_file(stored.storage_key, root=tmp_path)
    with pytest.raises(NotFoundError):
        read_tenant_file(stored.storage_key, root=tmp_path)


def test_storage_rejects_traversal_and_disallowed_extensions(tmp_path: Path) -> None:
    """Path traversal attempts, executables, and empty payloads are rejected."""
    org_id = uuid.uuid4()

    with pytest.raises(BadRequestError):
        resolve_storage_path("../../etc/passwd", root=tmp_path)

    with pytest.raises(BadRequestError):
        save_tenant_file(
            organization_id=org_id,
            filename="payload.exe",
            content_type="application/octet-stream",
            data=b"MZ",
            root=tmp_path,
        )

    with pytest.raises(BadRequestError):
        save_tenant_file(
            organization_id=org_id,
            filename="empty.pdf",
            content_type="application/pdf",
            data=b"",
            root=tmp_path,
        )

    assert sanitize_filename("..\\..\\secret.txt") == "secret.txt"
