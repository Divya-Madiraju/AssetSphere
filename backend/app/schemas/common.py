"""Common reusable Pydantic response schemas."""

from typing import Literal

from pydantic import BaseModel


class MessageResponse(BaseModel):
    """Simple confirmation envelope."""

    message: str


class CountResponse(BaseModel):
    """Simple numeric summary response."""

    count: int


SortOrder = Literal["asc", "desc"]
