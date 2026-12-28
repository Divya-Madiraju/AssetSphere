"""Tenant-scoped CRUD services for departments, locations, and asset categories."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ConflictError
from app.core.pagination import paginate_model
from app.core.tenancy import get_scoped_record
from app.models.structure import AssetCategory, Department, Location
from app.models.user import User
from app.schemas.structure import (
    AssetCategoryCreate,
    AssetCategoryUpdate,
    DepartmentCreate,
    DepartmentUpdate,
    LocationCreate,
    LocationUpdate,
)


def list_departments(
    db: Session,
    *,
    organization_id: uuid.UUID,
    page: int = 1,
    page_size: int = 50,
    search: str | None = None,
) -> tuple[list[Department], int]:
    """List departments within an organization."""
    stmt = (
        select(Department)
        .where(Department.organization_id == organization_id)
        .order_by(Department.name.asc())
    )
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(Department.name.ilike(pattern) | Department.code.ilike(pattern))
    return paginate_model(db, stmt, Department, page=page, page_size=page_size)


def create_department(
    db: Session,
    *,
    organization_id: uuid.UUID,
    payload: DepartmentCreate,
) -> Department:
    """Create a tenant-scoped department verifying parent and manager belong to tenant."""
    code = payload.code.strip().upper()
    if db.scalars(
        select(Department).where(
            Department.organization_id == organization_id,
            Department.code == code,
        )
    ).first():
        raise ConflictError("Department code already exists")

    if payload.manager_user_id is not None:
        get_scoped_record(
            db,
            User,
            payload.manager_user_id,
            organization_id,
            resource_name="Manager user",
        )
    if payload.parent_id is not None:
        get_scoped_record(
            db,
            Department,
            payload.parent_id,
            organization_id,
            resource_name="Parent department",
        )

    dept = Department(
        organization_id=organization_id,
        name=payload.name.strip(),
        code=code,
        cost_center=payload.cost_center.strip() if payload.cost_center else None,
        manager_user_id=payload.manager_user_id,
        parent_id=payload.parent_id,
        description=payload.description,
    )
    db.add(dept)
    db.commit()
    db.refresh(dept)
    return dept


def update_department(
    db: Session,
    *,
    organization_id: uuid.UUID,
    department_id: uuid.UUID,
    payload: DepartmentUpdate,
) -> Department:
    """Update a department with tenant-scoped relation and cycle validation."""
    dept = get_scoped_record(
        db,
        Department,
        department_id,
        organization_id,
        resource_name="Department",
    )
    data = payload.model_dump(exclude_unset=True)
    if data.get("manager_user_id") is not None:
        get_scoped_record(
            db,
            User,
            data["manager_user_id"],
            organization_id,
            resource_name="Manager user",
        )
    if data.get("parent_id") is not None:
        if data["parent_id"] == department_id:
            raise BadRequestError("Department cannot be its own parent")
        get_scoped_record(
            db,
            Department,
            data["parent_id"],
            organization_id,
            resource_name="Parent department",
        )
    for field, value in data.items():
        setattr(dept, field, value)
    db.commit()
    db.refresh(dept)
    return dept


def delete_department(
    db: Session,
    *,
    organization_id: uuid.UUID,
    department_id: uuid.UUID,
) -> None:
    """Delete a department within the tenant."""
    dept = get_scoped_record(
        db,
        Department,
        department_id,
        organization_id,
        resource_name="Department",
    )
    db.delete(dept)
    db.commit()


def list_locations(
    db: Session,
    *,
    organization_id: uuid.UUID,
    page: int = 1,
    page_size: int = 50,
    search: str | None = None,
) -> tuple[list[Location], int]:
    """List physical locations within an organization."""
    stmt = (
        select(Location)
        .where(Location.organization_id == organization_id)
        .order_by(Location.name.asc())
    )
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            Location.name.ilike(pattern)
            | Location.code.ilike(pattern)
            | Location.city.ilike(pattern)
        )
    return paginate_model(db, stmt, Location, page=page, page_size=page_size)


def create_location(
    db: Session,
    *,
    organization_id: uuid.UUID,
    payload: LocationCreate,
) -> Location:
    """Create a physical site/room location."""
    code = payload.code.strip().upper()
    if db.scalars(
        select(Location).where(
            Location.organization_id == organization_id,
            Location.code == code,
        )
    ).first():
        raise ConflictError("Location code already exists")

    loc = Location(
        organization_id=organization_id,
        name=payload.name.strip(),
        code=code,
        address=payload.address,
        city=payload.city,
        country=payload.country,
        building=payload.building,
        floor=payload.floor,
        room=payload.room,
    )
    db.add(loc)
    db.commit()
    db.refresh(loc)
    return loc


def update_location(
    db: Session,
    *,
    organization_id: uuid.UUID,
    location_id: uuid.UUID,
    payload: LocationUpdate,
) -> Location:
    """Update a physical location."""
    loc = get_scoped_record(db, Location, location_id, organization_id, resource_name="Location")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(loc, field, value)
    db.commit()
    db.refresh(loc)
    return loc


def delete_location(
    db: Session,
    *,
    organization_id: uuid.UUID,
    location_id: uuid.UUID,
) -> None:
    """Delete a location within the tenant."""
    loc = get_scoped_record(db, Location, location_id, organization_id, resource_name="Location")
    db.delete(loc)
    db.commit()


def list_categories(
    db: Session,
    *,
    organization_id: uuid.UUID,
    page: int = 1,
    page_size: int = 50,
    search: str | None = None,
) -> tuple[list[AssetCategory], int]:
    """List asset categories within an organization."""
    stmt = (
        select(AssetCategory)
        .where(AssetCategory.organization_id == organization_id)
        .order_by(AssetCategory.name.asc())
    )
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(AssetCategory.name.ilike(pattern) | AssetCategory.code.ilike(pattern))
    return paginate_model(db, stmt, AssetCategory, page=page, page_size=page_size)


def create_category(
    db: Session,
    *,
    organization_id: uuid.UUID,
    payload: AssetCategoryCreate,
) -> AssetCategory:
    """Create a tenant-scoped asset category with depreciation defaults."""
    code = payload.code.strip().upper()
    if db.scalars(
        select(AssetCategory).where(
            AssetCategory.organization_id == organization_id,
            AssetCategory.code == code,
        )
    ).first():
        raise ConflictError("Asset category code already exists")

    if payload.parent_id is not None:
        get_scoped_record(
            db,
            AssetCategory,
            payload.parent_id,
            organization_id,
            resource_name="Parent category",
        )

    cat = AssetCategory(
        organization_id=organization_id,
        name=payload.name.strip(),
        code=code,
        parent_id=payload.parent_id,
        default_depreciation_method=payload.default_depreciation_method,
        default_useful_life_months=payload.default_useful_life_months,
        default_salvage_percent=payload.default_salvage_percent,
        description=payload.description,
    )
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


def update_category(
    db: Session,
    *,
    organization_id: uuid.UUID,
    category_id: uuid.UUID,
    payload: AssetCategoryUpdate,
) -> AssetCategory:
    """Update an asset category preventing parent self-reference."""
    cat = get_scoped_record(
        db,
        AssetCategory,
        category_id,
        organization_id,
        resource_name="Asset category",
    )
    data = payload.model_dump(exclude_unset=True)
    if data.get("parent_id") is not None:
        if data["parent_id"] == category_id:
            raise BadRequestError("Category cannot be its own parent")
        get_scoped_record(
            db,
            AssetCategory,
            data["parent_id"],
            organization_id,
            resource_name="Parent category",
        )
    for field, value in data.items():
        setattr(cat, field, value)
    db.commit()
    db.refresh(cat)
    return cat


def delete_category(
    db: Session,
    *,
    organization_id: uuid.UUID,
    category_id: uuid.UUID,
) -> None:
    """Delete an asset category within the tenant."""
    cat = get_scoped_record(
        db,
        AssetCategory,
        category_id,
        organization_id,
        resource_name="Asset category",
    )
    db.delete(cat)
    db.commit()
