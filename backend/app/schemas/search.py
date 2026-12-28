"""Pydantic schemas for global tenant-scoped cross-entity search."""

import uuid

from pydantic import BaseModel


class SearchHit(BaseModel):
    """Unified search result pointing to an entity in AssetSphere."""

    entity_type: str
    entity_id: uuid.UUID
    title: str
    subtitle: str
    route: str


class GlobalSearchResponse(BaseModel):
    """Grouped cross-entity search results."""

    query: str
    total: int
    results: list[SearchHit]
