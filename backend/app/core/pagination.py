"""Shared pagination utilities and SQLAlchemy paginated query helper."""

from math import ceil
from typing import cast

from pydantic import BaseModel, Field
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session


class PageParams(BaseModel):
    """Standard query parameters for paginated endpoints."""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=200)

    @property
    def offset(self) -> int:
        """Compute zero-based SQL OFFSET from 1-based page."""
        return (self.page - 1) * self.page_size


class PaginatedResponse[T](BaseModel):
    """Generic envelope for paginated API collections."""

    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int


def compute_pages(total: int, page_size: int) -> int:
    """Compute total page count (minimum 1 when items exist, 0 when empty)."""
    if total <= 0:
        return 0
    return ceil(total / max(page_size, 1))


def paginate_scalars[T](
    db: Session,
    stmt: Select[tuple[T]],
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[T], int]:
    """Execute count query and return paginated ORM items alongside total count."""
    count_stmt = select(func.count()).select_from(stmt.order_by(None).subquery())
    total = int(db.execute(count_stmt).scalar_one() or 0)
    offset = (max(page, 1) - 1) * page_size
    rows = list(db.scalars(stmt.offset(offset).limit(page_size)).all())
    return cast(list[T], rows), total
