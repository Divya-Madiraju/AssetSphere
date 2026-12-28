"""Top-level API v1 router registration."""

from fastapi import APIRouter

from app.api.v1 import (
    analytics,
    asset_codes,
    assets,
    audit,
    auth,
    files,
    finance,
    health,
    inspections,
    maintenance,
    notifications,
    organizations,
    procurement,
    reports,
    search,
    structure,
    users,
    warranties,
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
api_router.include_router(procurement.router)
api_router.include_router(finance.router)
api_router.include_router(warranties.router)
api_router.include_router(inspections.router)
api_router.include_router(analytics.router)
api_router.include_router(reports.router)
api_router.include_router(search.router)
api_router.include_router(audit.router)
api_router.include_router(notifications.router)
api_router.include_router(files.router)
