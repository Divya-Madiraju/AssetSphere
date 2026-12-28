"""Unit tests for pagination utilities and common schemas."""

from sqlalchemy import Integer, String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from app.core.pagination import (
    PageParams,
    PaginatedResponse,
    compute_pages,
    paginate_model,
    paginate_scalars,
)
from app.schemas.common import MessageResponse


class _Base(DeclarativeBase):
    pass


class _Item(_Base):
    __tablename__ = "items"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)


def test_page_params_and_compute_pages() -> None:
    """PageParams offset and total pages math handle boundary values."""
    params = PageParams(page=3, page_size=25)
    assert params.offset == 50
    assert compute_pages(0, 20) == 0
    assert compute_pages(1, 20) == 1
    assert compute_pages(45, 20) == 3


def test_paginate_scalars_returns_slice_and_total() -> None:
    """SQLAlchemy paginate_scalars returns exact slice and total count."""
    engine = create_engine("sqlite:///:memory:")
    _Base.metadata.create_all(engine)

    with Session(engine) as db:
        for idx in range(1, 16):
            db.add(_Item(id=idx, name=f"Item {idx:02d}"))
        db.commit()

        stmt = select(_Item).order_by(_Item.id.asc())
        items, total = paginate_model(db, stmt, _Item, page=2, page_size=5)
        assert total == 15
        assert [item.id for item in items] == [6, 7, 8, 9, 10]
        raw_items, raw_total = paginate_scalars(db, stmt, page=1, page_size=3)
        assert raw_total == 15
        assert len(raw_items) == 3

        envelope = PaginatedResponse[str](
            items=[item.name for item in items],
            total=total,
            page=2,
            page_size=5,
            pages=compute_pages(total, 5),
        )
        assert envelope.pages == 3
        assert MessageResponse(message="ok").message == "ok"

    engine.dispose()
