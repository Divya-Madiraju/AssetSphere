"""Unit tests for Argon2 password hashing and JWT token utilities."""

import uuid
from datetime import timedelta

import pytest

from app.core.security import (
    TokenValidationError,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    verify_password,
)


def test_argon2_password_hashing_and_verification() -> None:
    """Hashed passwords verify positively for matching input and reject mismatches."""
    secret = "Enterprise#Pass2026"
    digest = hash_password(secret)
    assert digest != secret
    assert digest.startswith("$argon2")
    assert verify_password(secret, digest) is True
    assert verify_password("wrong-password", digest) is False
    assert verify_password(secret, "corrupted-hash") is False


def test_access_and_refresh_jwt_roundtrip_and_type_checks() -> None:
    """Access and refresh JWTs decode claims properly and reject cross-type usage."""
    uid = uuid.uuid4()
    org_id = uuid.uuid4()
    fam_id = uuid.uuid4()
    jti = uuid.uuid4()

    access = create_access_token(user_id=uid, organization_id=org_id, role="asset_manager")
    refresh = create_refresh_token(
        user_id=uid,
        organization_id=org_id,
        family_id=fam_id,
        token_id=jti,
    )

    access_claims = decode_token(access, expected_type="access")
    assert access_claims["sub"] == str(uid)
    assert access_claims["org_id"] == str(org_id)
    assert access_claims["role"] == "asset_manager"

    refresh_claims = decode_token(refresh, expected_type="refresh")
    assert refresh_claims["fam"] == str(fam_id)
    assert refresh_claims["jti"] == str(jti)

    with pytest.raises(TokenValidationError):
        decode_token(refresh, expected_type="access")

    expired = create_access_token(
        user_id=uid,
        organization_id=org_id,
        role="viewer",
        expires_delta=timedelta(seconds=-5),
    )
    with pytest.raises(TokenValidationError):
        decode_token(expired, expected_type="access")


def test_hash_token_is_deterministic_sha256() -> None:
    """Refresh token SHA-256 digests are deterministic 64-char hex strings."""
    token = "sample-refresh-token"
    h1 = hash_token(token)
    h2 = hash_token(token)
    assert h1 == h2
    assert len(h1) == 64
    assert h1 != token
