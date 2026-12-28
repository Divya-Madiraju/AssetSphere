"""Pydantic schemas for authentication, registration, and token rotation."""

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class RegisterOrganizationRequest(BaseModel):
    """Self-service enterprise workspace registration creating org and org_admin."""

    organization_name: str = Field(min_length=2, max_length=160)
    organization_slug: str = Field(min_length=2, max_length=80, pattern=r"^[a-z0-9-]+$")
    currency: str = Field(default="USD", min_length=3, max_length=10)
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    """Email and password authentication payload."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshTokenRequest(BaseModel):
    """Refresh token rotation payload."""

    refresh_token: str = Field(min_length=10)


class LogoutRequest(BaseModel):
    """Optional refresh token to revoke on sign-out."""

    refresh_token: str | None = None


class ChangePasswordRequest(BaseModel):
    """Authenticated user password change request."""

    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class AuthenticatedUserResponse(BaseModel):
    """Public profile and effective RBAC capabilities for signed-in user."""

    id: uuid.UUID
    organization_id: uuid.UUID
    organization_name: str
    organization_slug: str
    currency: str
    email: str
    full_name: str
    role: str
    job_title: str | None
    is_active: bool
    permissions: list[str]
    last_login_at: datetime | None


class TokenPairResponse(BaseModel):
    """JWT access token and rotating refresh token pair."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class AuthSessionResponse(BaseModel):
    """Combined token pair and user profile returned on login/register/refresh."""

    tokens: TokenPairResponse
    user: AuthenticatedUserResponse
