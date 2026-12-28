"""Top-level API v1 router registration."""

from fastapi import APIRouter

from app.api.v1 import auth, health, organizations, structure, users

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(organizations.router)
api_router.include_router(users.router)
api_router.include_router(structure.router)
