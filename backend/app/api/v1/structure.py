"""Departments, physical locations, and asset categories API endpoints."""

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.pagination import PaginatedResponse, compute_pages
from app.core.rbac import Permission
from app.core.tenancy import TenantContext, require_permission
from app.schemas.common import MessageResponse
from app.schemas.structure import (
    AssetCategoryCreate,
    AssetCategoryResponse,
    AssetCategoryUpdate,
    DepartmentCreate,
    DepartmentResponse,
    DepartmentUpdate,
    LocationCreate,
    LocationResponse,
    LocationUpdate,
)
from app.services.structure_service import (
    create_category,
    create_department,
    create_location,
    delete_category,
    delete_department,
    delete_location,
    list_categories,
    list_departments,
    list_locations,
    update_category,
    update_department,
    update_location,
)

router = APIRouter(tags=["Organization Structure"])


@router.get("/departments", response_model=PaginatedResponse[DepartmentResponse])
def get_departments(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    search: str | None = None,
    ctx: TenantContext = Depends(require_permission(Permission.STRUCTURE_READ)),
    db: Session = Depends(get_db),
) -> PaginatedResponse[DepartmentResponse]:
    """List departments in the current organization."""
    items, total = list_departments(
        db,
        organization_id=ctx.organization_id,
        page=page,
        page_size=page_size,
        search=search,
    )
    return PaginatedResponse(
        items=[DepartmentResponse.model_validate(d) for d in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=compute_pages(total, page_size),
    )


@router.post(
    "/departments",
    response_model=DepartmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def post_department(
    payload: DepartmentCreate,
    ctx: TenantContext = Depends(require_permission(Permission.STRUCTURE_WRITE)),
    db: Session = Depends(get_db),
) -> DepartmentResponse:
    """Create a department."""
    dept = create_department(db, organization_id=ctx.organization_id, payload=payload)
    return DepartmentResponse.model_validate(dept)


@router.patch("/departments/{department_id}", response_model=DepartmentResponse)
def patch_department(
    department_id: uuid.UUID,
    payload: DepartmentUpdate,
    ctx: TenantContext = Depends(require_permission(Permission.STRUCTURE_WRITE)),
    db: Session = Depends(get_db),
) -> DepartmentResponse:
    """Update a department."""
    dept = update_department(
        db,
        organization_id=ctx.organization_id,
        department_id=department_id,
        payload=payload,
    )
    return DepartmentResponse.model_validate(dept)


@router.delete("/departments/{department_id}", response_model=MessageResponse)
def remove_department(
    department_id: uuid.UUID,
    ctx: TenantContext = Depends(require_permission(Permission.STRUCTURE_WRITE)),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Delete a department."""
    delete_department(db, organization_id=ctx.organization_id, department_id=department_id)
    return MessageResponse(message="Department deleted")


@router.get("/locations", response_model=PaginatedResponse[LocationResponse])
def get_locations(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    search: str | None = None,
    ctx: TenantContext = Depends(require_permission(Permission.STRUCTURE_READ)),
    db: Session = Depends(get_db),
) -> PaginatedResponse[LocationResponse]:
    """List physical locations in the current organization."""
    items, total = list_locations(
        db,
        organization_id=ctx.organization_id,
        page=page,
        page_size=page_size,
        search=search,
    )
    return PaginatedResponse(
        items=[LocationResponse.model_validate(loc) for loc in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=compute_pages(total, page_size),
    )


@router.post(
    "/locations",
    response_model=LocationResponse,
    status_code=status.HTTP_201_CREATED,
)
def post_location(
    payload: LocationCreate,
    ctx: TenantContext = Depends(require_permission(Permission.STRUCTURE_WRITE)),
    db: Session = Depends(get_db),
) -> LocationResponse:
    """Create a physical location."""
    loc = create_location(db, organization_id=ctx.organization_id, payload=payload)
    return LocationResponse.model_validate(loc)


@router.patch("/locations/{location_id}", response_model=LocationResponse)
def patch_location(
    location_id: uuid.UUID,
    payload: LocationUpdate,
    ctx: TenantContext = Depends(require_permission(Permission.STRUCTURE_WRITE)),
    db: Session = Depends(get_db),
) -> LocationResponse:
    """Update a physical location."""
    loc = update_location(
        db,
        organization_id=ctx.organization_id,
        location_id=location_id,
        payload=payload,
    )
    return LocationResponse.model_validate(loc)


@router.delete("/locations/{location_id}", response_model=MessageResponse)
def remove_location(
    location_id: uuid.UUID,
    ctx: TenantContext = Depends(require_permission(Permission.STRUCTURE_WRITE)),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Delete a location."""
    delete_location(db, organization_id=ctx.organization_id, location_id=location_id)
    return MessageResponse(message="Location deleted")


@router.get("/categories", response_model=PaginatedResponse[AssetCategoryResponse])
def get_categories(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    search: str | None = None,
    ctx: TenantContext = Depends(require_permission(Permission.STRUCTURE_READ)),
    db: Session = Depends(get_db),
) -> PaginatedResponse[AssetCategoryResponse]:
    """List asset categories in the current organization."""
    items, total = list_categories(
        db,
        organization_id=ctx.organization_id,
        page=page,
        page_size=page_size,
        search=search,
    )
    return PaginatedResponse(
        items=[AssetCategoryResponse.model_validate(c) for c in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=compute_pages(total, page_size),
    )


@router.post(
    "/categories",
    response_model=AssetCategoryResponse,
    status_code=status.HTTP_201_CREATED,
)
def post_category(
    payload: AssetCategoryCreate,
    ctx: TenantContext = Depends(require_permission(Permission.STRUCTURE_WRITE)),
    db: Session = Depends(get_db),
) -> AssetCategoryResponse:
    """Create an asset category."""
    cat = create_category(db, organization_id=ctx.organization_id, payload=payload)
    return AssetCategoryResponse.model_validate(cat)


@router.patch("/categories/{category_id}", response_model=AssetCategoryResponse)
def patch_category(
    category_id: uuid.UUID,
    payload: AssetCategoryUpdate,
    ctx: TenantContext = Depends(require_permission(Permission.STRUCTURE_WRITE)),
    db: Session = Depends(get_db),
) -> AssetCategoryResponse:
    """Update an asset category."""
    cat = update_category(
        db,
        organization_id=ctx.organization_id,
        category_id=category_id,
        payload=payload,
    )
    return AssetCategoryResponse.model_validate(cat)


@router.delete("/categories/{category_id}", response_model=MessageResponse)
def remove_category(
    category_id: uuid.UUID,
    ctx: TenantContext = Depends(require_permission(Permission.STRUCTURE_WRITE)),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Delete an asset category."""
    delete_category(db, organization_id=ctx.organization_id, category_id=category_id)
    return MessageResponse(message="Asset category deleted")
