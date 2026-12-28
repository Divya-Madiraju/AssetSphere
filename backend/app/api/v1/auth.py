"""Authentication, JWT token rotation, profile, and RBAC metadata endpoints."""

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rbac import RoleDefinition, list_role_definitions
from app.core.tenancy import TenantContext, get_tenant_context
from app.models.organization import Organization
from app.schemas.auth import (
    AuthenticatedUserResponse,
    AuthSessionResponse,
    ChangePasswordRequest,
    LoginRequest,
    LogoutRequest,
    RefreshTokenRequest,
    RegisterOrganizationRequest,
)
from app.schemas.common import MessageResponse
from app.services.auth_service import (
    authenticate_user,
    build_user_profile,
    change_user_password,
    register_organization_and_admin,
    revoke_all_user_tokens,
    revoke_refresh_token,
    rotate_refresh_token,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _client_meta(request: Request) -> tuple[str | None, str | None]:
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("User-Agent")
    return ip_address, user_agent


@router.post(
    "/register",
    response_model=AuthSessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register organization workspace and admin account",
)
def register(
    payload: RegisterOrganizationRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> AuthSessionResponse:
    """Create a new tenant organization and initial Organization Admin."""
    ip_address, user_agent = _client_meta(request)
    return register_organization_and_admin(
        db,
        payload,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.post(
    "/login",
    response_model=AuthSessionResponse,
    summary="Authenticate user and issue JWT token pair",
)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> AuthSessionResponse:
    """Verify credentials and issue short-lived access + rotating refresh token."""
    ip_address, user_agent = _client_meta(request)
    return authenticate_user(
        db,
        email=payload.email,
        password=payload.password,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.post(
    "/refresh",
    response_model=AuthSessionResponse,
    summary="Rotate refresh token and issue fresh access token",
)
def refresh(
    payload: RefreshTokenRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> AuthSessionResponse:
    """Rotate refresh token; revokes entire session family on token reuse."""
    ip_address, user_agent = _client_meta(request)
    return rotate_refresh_token(
        db,
        raw_refresh_token=payload.refresh_token,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Revoke current refresh token family",
)
def logout(
    payload: LogoutRequest,
    ctx: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Invalidate the provided refresh token family."""
    if payload.refresh_token:
        revoke_refresh_token(
            db,
            raw_refresh_token=payload.refresh_token,
            user_id=ctx.user.id,
        )
    return MessageResponse(message="Logged out successfully")


@router.post(
    "/logout-all",
    response_model=MessageResponse,
    summary="Revoke all active refresh tokens for current user",
)
def logout_all(
    ctx: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Sign out of all active sessions for the authenticated user."""
    revoke_all_user_tokens(db, user_id=ctx.user.id)
    return MessageResponse(message="All sessions revoked")


@router.get(
    "/me",
    response_model=AuthenticatedUserResponse,
    summary="Get authenticated user profile and effective permissions",
)
def me(
    ctx: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
) -> AuthenticatedUserResponse:
    """Return current user details, active organization metadata, and permissions."""
    org = db.get(Organization, ctx.organization_id)
    assert org is not None
    return build_user_profile(ctx.user, org)


@router.post(
    "/change-password",
    response_model=MessageResponse,
    summary="Change authenticated user password",
)
def change_password(
    payload: ChangePasswordRequest,
    ctx: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Update password after verifying current password and revoke existing sessions."""
    change_user_password(
        db,
        user=ctx.user,
        current_password=payload.current_password,
        new_password=payload.new_password,
    )
    return MessageResponse(message="Password updated successfully")


@router.get(
    "/roles",
    response_model=list[RoleDefinition],
    summary="List enterprise RBAC roles and permissions matrix",
)
def list_roles(
    _ctx: TenantContext = Depends(get_tenant_context),
) -> list[RoleDefinition]:
    """Return all eight RBAC roles and their granted granular permissions."""
    return list_role_definitions()
