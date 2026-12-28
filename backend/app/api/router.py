"""Top-level API v1 router registration."""

from fastapi import APIRouter

from app.api.v1 import (
    asset_codes,
    assets,
    audit,
    auth,
    files,
    finance,
    health,
    maintenance,
    notifications,
    organizations,
    structure,
    users,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(organizations.router)
api_router.include_router(users.router)
api_router.include_router(structure.router)
api_router.include_router(assets.router)
api_router.include_router(asset_codes.router)
api_router.include_router(maintenance.router)
api_router.include_router(finance.router)
api_router.include_router(audit.router)
api_router.include_router(notifications.router)
api_router.include_router(files.router)
