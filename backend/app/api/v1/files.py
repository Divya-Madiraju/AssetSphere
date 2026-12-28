"""Secure tenant-scoped attachment upload, listing, download, and deletion endpoints."""

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rbac import Permission
from app.core.storage import delete_tenant_file, read_tenant_file, save_tenant_file
from app.core.tenancy import TenantContext, get_scoped_record, require_permission
from app.models.file_attachment import FileAttachment
from app.schemas.common import MessageResponse
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/files", tags=["File Attachments"])


class FileAttachmentResponse(BaseModel):
    """Serialized file attachment metadata."""

    id: uuid.UUID
    organization_id: uuid.UUID
    entity_type: str
    entity_id: str
    category: str
    original_filename: str
    content_type: str
    size_bytes: int
    sha256: str
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("", response_model=list[FileAttachmentResponse])
def list_attachments(
    entity_type: str | None = None,
    entity_id: str | None = None,
    ctx: TenantContext = Depends(require_permission(Permission.FILES_READ)),
    db: Session = Depends(get_db),
) -> list[FileAttachmentResponse]:
    """List tenant file attachments optionally filtered by entity."""
    stmt = (
        select(FileAttachment)
        .where(FileAttachment.organization_id == ctx.organization_id)
        .order_by(FileAttachment.created_at.desc())
    )
    if entity_type:
        stmt = stmt.where(FileAttachment.entity_type == entity_type)
    if entity_id:
        stmt = stmt.where(FileAttachment.entity_id == entity_id)
    rows = list(db.scalars(stmt).all())
    return [FileAttachmentResponse.model_validate(item) for item in rows]


@router.post("", response_model=FileAttachmentResponse, status_code=status.HTTP_201_CREATED)
async def upload_attachment(
    entity_type: str = Form(...),
    entity_id: str = Form(...),
    category: str = Form("document"),
    file: UploadFile = File(...),
    ctx: TenantContext = Depends(require_permission(Permission.FILES_WRITE)),
    db: Session = Depends(get_db),
) -> FileAttachmentResponse:
    """Securely store an uploaded document and record tenant-scoped metadata."""
    data = await file.read()
    stored = save_tenant_file(
        organization_id=ctx.organization_id,
        filename=file.filename or "upload.bin",
        content_type=file.content_type,
        data=data,
    )
    attachment = FileAttachment(
        organization_id=ctx.organization_id,
        uploaded_by_user_id=ctx.user.id,
        entity_type=entity_type.strip()[:64],
        entity_id=entity_id.strip()[:64],
        category=category.strip()[:40],
        original_filename=stored.original_filename,
        storage_key=stored.storage_key,
        content_type=stored.content_type,
        size_bytes=stored.size_bytes,
        sha256=stored.sha256,
    )
    db.add(attachment)
    db.flush()

    record_audit_log(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        action="file.uploaded",
        entity_type=attachment.entity_type,
        entity_id=attachment.entity_id,
        summary=f"Uploaded attachment {attachment.original_filename}",
        changes={"attachment_id": str(attachment.id), "size_bytes": attachment.size_bytes},
    )
    db.commit()
    db.refresh(attachment)
    return FileAttachmentResponse.model_validate(attachment)


@router.get("/{attachment_id}/download")
def download_attachment(
    attachment_id: uuid.UUID,
    ctx: TenantContext = Depends(require_permission(Permission.FILES_READ)),
    db: Session = Depends(get_db),
) -> Response:
    """Download a tenant-scoped attachment by UUID."""
    attachment = get_scoped_record(
        db,
        FileAttachment,
        attachment_id,
        ctx.organization_id,
        resource_name="Attachment",
    )
    content = read_tenant_file(attachment.storage_key)
    return Response(
        content=content,
        media_type=attachment.content_type,
        headers={
            "Content-Disposition": f'attachment; filename="{attachment.original_filename}"',
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.delete("/{attachment_id}", response_model=MessageResponse)
def remove_attachment(
    attachment_id: uuid.UUID,
    ctx: TenantContext = Depends(require_permission(Permission.FILES_WRITE)),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Delete an attachment from metadata and storage."""
    attachment = get_scoped_record(
        db,
        FileAttachment,
        attachment_id,
        ctx.organization_id,
        resource_name="Attachment",
    )
    delete_tenant_file(attachment.storage_key)
    db.delete(attachment)
    db.commit()
    return MessageResponse(message="Attachment deleted")
