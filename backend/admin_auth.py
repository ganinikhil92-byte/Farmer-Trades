"""
Farmer Trades — Dedicated Administration Authentication & RBAC Guards.
Enforces audience='admin' JWTs, server-side session revocation checks,
and granular permission verification.
"""

import hashlib
from datetime import datetime, timezone
from typing import Optional, Callable
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

import auth
import admin_models
import admin_mfa
from database import get_db


admin_bearer = HTTPBearer(auto_error=False)


def hash_token(token: str) -> str:
    """Returns a deterministic SHA-256 hex digest of a JWT for session tracking."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def has_permission(permissions: list[str], required: str) -> bool:
    """Checks if a permission list satisfies a required permission key."""
    if "*" in permissions:
        return True
    if required in permissions:
        return True
    # Support wildcard resource prefix e.g. 'farmers:*'
    resource = required.split(":", 1)[0]
    return f"{resource}:*" in permissions


def require_admin_session(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(admin_bearer),
    db: Session = Depends(get_db),
) -> dict:
    """
    Validates an admin portal request:
    1. Decodes Bearer JWT with required_audience='admin' (rejects dev-tokens & app-only tokens)
    2. Verifies active, non-revoked AdminSession when session tracking is present
    3. Verifies active AdminUser + AdminRole permissions in SQLite
    """
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Admin authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    raw_token = credentials.credentials.strip()
    payload = auth.decode_access_token(raw_token, required_audience="admin")
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired admin token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if payload.get("dev"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Development tokens are not permitted on the admin portal.",
        )

    email = (payload.get("email") or payload.get("sub") or "").strip().lower()
    if not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed admin token.",
        )

    # Check server-side session revocation
    token_digest = hash_token(raw_token)
    session_row = (
        db.query(admin_models.AdminSession)
        .filter(admin_models.AdminSession.token_hash == token_digest)
        .first()
    )
    if not session_row:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Admin session not found. Please log in again.",
        )
    if session_row.revoked:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Admin session has been revoked.",
        )
    try:
        exp_dt = datetime.fromisoformat(session_row.expires_at)
        if exp_dt.tzinfo is None:
            exp_dt = exp_dt.replace(tzinfo=timezone.utc)
        if datetime.now(timezone.utc) > exp_dt:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Admin session has expired.",
            )
    except ValueError:
        pass

    # Verify active AdminUser & Role
    admin_user = (
        db.query(admin_models.AdminUser)
        .filter(admin_models.AdminUser.email == email)
        .first()
    )
    if not admin_user or not admin_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your administrator account is inactive or not authorized.",
        )

    role_row = (
        db.query(admin_models.AdminRole)
        .filter(admin_models.AdminRole.id == admin_user.admin_role_id)
        .first()
    )
    if not role_row:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Assigned admin role not found.",
        )

    # SECURITY: Reject pre-MFA or unverified tokens for mandatory MFA roles (super_admin, admin)
    if role_row.name in admin_mfa.MANDATORY_MFA_ROLES:
        if not admin_user.mfa_enabled or payload.get("mfa_verified") is not True:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="MFA verification required for this administrator session.",
                headers={"WWW-Authenticate": "Bearer"},
            )

    permissions = role_row.get_permissions()
    return {
        "adminUserId": admin_user.id,
        "email": admin_user.email,
        "name": admin_user.name,
        "roleName": role_row.name,
        "roleDisplayName": role_row.display_name,
        "permissions": permissions,
        "isSuperAdmin": "*" in permissions or role_row.name == "super_admin",
        "sessionId": session_row.session_id,
        "tokenHash": token_digest,
        "mfaVerified": bool(payload.get("mfa_verified")),
    }


def require_permission(permission: str) -> Callable:
    """FastAPI dependency enforcing a specific RBAC permission key."""
    def _checker(admin_ctx: dict = Depends(require_admin_session)) -> dict:
        if not has_permission(admin_ctx.get("permissions", []), permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required permission: {permission}",
            )
        return admin_ctx

    return _checker
