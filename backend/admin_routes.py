"""
Farmer Trades — Administration Portal API Router (/api/admin/*).
Provides dedicated admin authentication, session management, RBAC role & user
administration, audit log querying, and dashboard KPI aggregation.
"""

import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

import auth
import db_models
import admin_models
import admin_auth
import admin_mfa
import admin_middleware
from config import settings
from database import get_db


router = APIRouter()


class AdminLoginRequest(BaseModel):
    email: str
    password: str


class MfaEnrollInitiateRequest(BaseModel):
    challengeToken: Optional[str] = None


class MfaEnrollVerifyRequest(BaseModel):
    challengeToken: Optional[str] = None
    otpCode: str


class MfaVerifyRequest(BaseModel):
    challengeToken: str
    otpCode: str


class MfaRecoveryRequest(BaseModel):
    challengeToken: str
    recoveryCode: str


class MfaRegenerateCodesRequest(BaseModel):
    otpCode: str


class CreateAdminUserRequest(BaseModel):
    email: str
    name: str
    roleName: str
    password: Optional[str] = None


class UpdateAdminUserRequest(BaseModel):
    roleName: Optional[str] = None
    isActive: Optional[bool] = None
    name: Optional[str] = None


def _issue_admin_session(
    db: Session,
    request: Request,
    admin_user: admin_models.AdminUser,
    role_row: admin_models.AdminRole,
    client_ip: str,
    audit_action: str = "LOGIN_SUCCESS",
    audit_details: Optional[dict] = None,
    mfa_verified: bool = False,
) -> dict:
    """Issues a tracked admin session and audience='admin' JWT."""
    if role_row.name in admin_mfa.MANDATORY_MFA_ROLES and not (mfa_verified and admin_user.mfa_enabled):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="MFA verification is mandatory before issuing an administrator session.",
        )

    session_id = uuid.uuid4().hex
    now = datetime.now(timezone.utc)
    expires_delta = timedelta(hours=12)
    expires_at = now + expires_delta

    token = auth.create_access_token(
        data={
            "sub": admin_user.email,
            "email": admin_user.email,
            "name": admin_user.name,
            "role": "admin",
            "admin_role": role_row.name,
            "mfa_verified": bool(mfa_verified),
            "jti": session_id,
        },
        expires_delta=expires_delta,
        audience="admin",
    )

    session_row = admin_models.AdminSession(
        session_id=session_id,
        admin_email=admin_user.email,
        role_name=role_row.name,
        token_hash=admin_auth.hash_token(token),
        ip_address=client_ip,
        user_agent=request.headers.get("user-agent", "")[:500],
        created_at=now.isoformat(),
        expires_at=expires_at.isoformat(),
        revoked=0,
    )
    db.add(session_row)
    admin_user.last_login = now.isoformat()
    db.commit()

    details = {"roleDisplayName": role_row.display_name}
    if audit_details:
        details.update(audit_details)

    admin_middleware.record_audit_log(
        db,
        admin_email=admin_user.email,
        admin_role=role_row.name,
        action=audit_action,
        resource_type="admin_session",
        resource_id=session_id,
        details=details,
        ip_address=client_ip,
    )

    permissions = role_row.get_permissions()
    return {
        "success": True,
        "token": token,
        "admin": {
            "adminUserId": admin_user.id,
            "email": admin_user.email,
            "name": admin_user.name,
            "role": "admin",
            "roleName": role_row.name,
            "roleDisplayName": role_row.display_name,
            "permissions": permissions,
            "isSuperAdmin": "*" in permissions or role_row.name == "super_admin",
            "sessionId": session_id,
            "mfaEnabled": bool(admin_user.mfa_enabled),
        },
    }


def _resolve_enrollment_actor(
    request: Request,
    challenge_token: Optional[str],
    db: Session,
) -> tuple[admin_models.AdminUser, admin_models.AdminRole, Optional[admin_models.AdminMfaChallenge]]:
    """Resolves either a restricted mfa_enroll challenge or an authenticated admin session."""
    if challenge_token:
        challenge, err = admin_mfa.decode_and_load_challenge(
            db, challenge_token, expected_type="mfa_enroll"
        )
        if err or not challenge:
            raise HTTPException(status_code=401, detail=err or "Invalid MFA enrollment challenge.")
        admin_user = (
            db.query(admin_models.AdminUser)
            .filter(admin_models.AdminUser.email == challenge.admin_email)
            .first()
        )
        if not admin_user or not admin_user.is_active:
            raise HTTPException(status_code=403, detail="Administrator account is inactive.")
        role_row = (
            db.query(admin_models.AdminRole)
            .filter(admin_models.AdminRole.id == admin_user.admin_role_id)
            .first()
        )
        if not role_row:
            raise HTTPException(status_code=403, detail="Admin role configuration missing.")
        return admin_user, role_row, challenge

    auth_header = request.headers.get("authorization", "")
    if not auth_header.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Authentication or enrollment challenge required.")
    from fastapi.security import HTTPAuthorizationCredentials
    creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=auth_header[7:].strip())
    admin_ctx = admin_auth.require_admin_session(request=request, credentials=creds, db=db)
    admin_user = (
        db.query(admin_models.AdminUser)
        .filter(admin_models.AdminUser.email == admin_ctx["email"])
        .first()
    )
    role_row = (
        db.query(admin_models.AdminRole)
        .filter(admin_models.AdminRole.id == admin_user.admin_role_id)
        .first()
    )
    return admin_user, role_row, None


@router.post("/auth/login")
def admin_login(
    req: AdminLoginRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Authenticates an authorized administrator; enforces MFA challenge when required."""
    client_ip = admin_middleware.get_client_ip(request)
    admin_middleware.check_admin_rate_limit(client_ip)

    email_clean = req.email.strip().lower()
    if not email_clean or not req.password:
        raise HTTPException(status_code=400, detail="Email and password are required.")

    admin_user = (
        db.query(admin_models.AdminUser)
        .filter(admin_models.AdminUser.email == email_clean)
        .first()
    )
    if not admin_user or not admin_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is not authorized for the Administration Portal.",
        )

    user_row = db.query(db_models.User).filter(db_models.User.email == email_clean).first()
    if not user_row or not auth.verify_password(req.password, user_row.password_hash):
        admin_middleware.record_audit_log(
            db,
            admin_email=email_clean,
            admin_role="unknown",
            action="LOGIN_FAILED",
            resource_type="admin_session",
            details={"reason": "invalid_credentials"},
            ip_address=client_ip,
        )
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    role_row = (
        db.query(admin_models.AdminRole)
        .filter(admin_models.AdminRole.id == admin_user.admin_role_id)
        .first()
    )
    if not role_row:
        raise HTTPException(status_code=403, detail="Admin role configuration missing.")

    admin_middleware.clear_admin_rate_limit(client_ip)

    requires_mfa = (
        role_row.name in admin_mfa.MANDATORY_MFA_ROLES or bool(admin_user.mfa_enabled)
    )
    if requires_mfa:
        if admin_user.mfa_enabled and admin_user.mfa_secret_enc:
            challenge_token = admin_mfa.create_mfa_challenge(
                db, admin_user.email, challenge_type="mfa_verify", ttl_minutes=5
            )
            return {
                "success": True,
                "mfaRequired": True,
                "mfaEnrolled": True,
                "enrollmentRequired": False,
                "challengeToken": challenge_token,
                "admin": {
                    "email": admin_user.email,
                    "name": admin_user.name,
                    "roleName": role_row.name,
                    "roleDisplayName": role_row.display_name,
                },
            }
        # Restricted initial enrollment path (no full session or permissions issued)
        challenge_token = admin_mfa.create_mfa_challenge(
            db, admin_user.email, challenge_type="mfa_enroll", ttl_minutes=10
        )
        return {
            "success": True,
            "mfaRequired": True,
            "mfaEnrolled": False,
            "enrollmentRequired": True,
            "challengeToken": challenge_token,
            "admin": {
                "email": admin_user.email,
                "name": admin_user.name,
                "roleName": role_row.name,
                "roleDisplayName": role_row.display_name,
            },
        }

    return _issue_admin_session(db, request, admin_user, role_row, client_ip)


@router.get("/auth/mfa/status")
def get_mfa_status(
    admin_ctx: dict = Depends(admin_auth.require_admin_session),
    db: Session = Depends(get_db),
):
    """Returns MFA enrollment status and remaining recovery code count."""
    admin_user = (
        db.query(admin_models.AdminUser)
        .filter(admin_models.AdminUser.email == admin_ctx["email"])
        .first()
    )
    remaining = (
        db.query(admin_models.AdminRecoveryCode)
        .filter(
            admin_models.AdminRecoveryCode.admin_email == admin_ctx["email"],
            admin_models.AdminRecoveryCode.used == 0,
        )
        .count()
    )
    return {
        "success": True,
        "mfaEnabled": bool(admin_user.mfa_enabled) if admin_user else False,
        "mfaRequiredForRole": admin_ctx["roleName"] in admin_mfa.MANDATORY_MFA_ROLES,
        "enrolledAt": admin_user.mfa_enrolled_at if admin_user else None,
        "remainingRecoveryCodes": remaining,
    }


@router.post("/auth/mfa/enroll/initiate")
def initiate_mfa_enrollment(
    req: MfaEnrollInitiateRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Generates a TOTP secret (stored encrypted as pending) and QR code URI."""
    admin_user, role_row, _challenge = _resolve_enrollment_actor(
        request, req.challengeToken, db
    )
    if admin_user.mfa_enabled and admin_user.mfa_secret_enc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="MFA is already enabled and cannot be replaced without recovery.",
        )

    secret = admin_mfa.generate_totp_secret()
    admin_user.mfa_pending_secret_enc = admin_mfa.encrypt_totp_secret(secret)
    db.commit()

    uri = admin_mfa.get_provisioning_uri(secret, admin_user.email)
    qr_data_uri = admin_mfa.generate_qr_svg_data_uri(uri)

    admin_middleware.record_audit_log(
        db,
        admin_email=admin_user.email,
        admin_role=role_row.name,
        action="MFA_ENROLL_INITIATED",
        resource_type="admin_mfa",
        resource_id=str(admin_user.id),
        ip_address=admin_middleware.get_client_ip(request),
    )

    return {
        "success": True,
        "qrCodeDataUri": qr_data_uri,
        "manualKey": secret,
        "issuer": "Farmer Trades Admin",
        "accountName": admin_user.email,
    }


@router.post("/auth/mfa/enroll/verify")
def verify_mfa_enrollment(
    req: MfaEnrollVerifyRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Verifies initial 6-digit TOTP, activates MFA, issues recovery codes, and completes login if challenged."""
    client_ip = admin_middleware.get_client_ip(request)
    admin_middleware.check_admin_rate_limit(f"mfa:{client_ip}")

    admin_user, role_row, challenge = _resolve_enrollment_actor(
        request, req.challengeToken, db
    )
    if admin_user.mfa_enabled and admin_user.mfa_secret_enc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="MFA is already enabled for this account.",
        )
    if not admin_user.mfa_pending_secret_enc:
        raise HTTPException(
            status_code=400,
            detail="No pending MFA enrollment found. Please initiate enrollment first.",
        )

    pending_secret = admin_mfa.decrypt_totp_secret(admin_user.mfa_pending_secret_enc)
    ok, _step = admin_mfa.verify_totp_with_replay_protection(
        db, admin_user, pending_secret, req.otpCode, persist_step=True
    )
    if not ok:
        if challenge:
            challenge.attempts += 1
            db.commit()
        raise HTTPException(status_code=400, detail="Invalid 6-digit authenticator code.")

    admin_middleware.clear_admin_rate_limit(f"mfa:{client_ip}")
    admin_user.mfa_secret_enc = admin_user.mfa_pending_secret_enc
    admin_user.mfa_pending_secret_enc = None
    admin_user.mfa_enabled = 1
    admin_user.mfa_enrolled_at = datetime.now(timezone.utc).isoformat()
    db.commit()

    recovery_codes = admin_mfa.replace_recovery_codes(db, admin_user.email)

    admin_middleware.record_audit_log(
        db,
        admin_email=admin_user.email,
        admin_role=role_row.name,
        action="MFA_ENABLED",
        resource_type="admin_mfa",
        resource_id=str(admin_user.id),
        ip_address=client_ip,
    )

    if challenge:
        if not admin_mfa.mark_challenge_consumed(db, challenge.challenge_id):
            raise HTTPException(status_code=401, detail="MFA challenge already consumed.")
        session_resp = _issue_admin_session(
            db,
            request,
            admin_user,
            role_row,
            client_ip,
            audit_action="MFA_ENROLL_LOGIN_SUCCESS",
            mfa_verified=True,
        )
        session_resp["recoveryCodes"] = recovery_codes
        return session_resp

    return {
        "success": True,
        "mfaEnabled": True,
        "recoveryCodes": recovery_codes,
    }


@router.post("/auth/mfa/verify")
def verify_mfa_login(
    req: MfaVerifyRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Verifies a 6-digit TOTP against an active mfa_verify challenge and issues a full admin session."""
    client_ip = admin_middleware.get_client_ip(request)
    admin_middleware.check_admin_rate_limit(f"mfa:{client_ip}")

    challenge, err = admin_mfa.decode_and_load_challenge(
        db, req.challengeToken, expected_type="mfa_verify"
    )
    if err or not challenge:
        raise HTTPException(status_code=401, detail=err or "Invalid MFA challenge.")

    admin_user = (
        db.query(admin_models.AdminUser)
        .filter(admin_models.AdminUser.email == challenge.admin_email)
        .first()
    )
    if not admin_user or not admin_user.is_active or not admin_user.mfa_enabled or not admin_user.mfa_secret_enc:
        raise HTTPException(status_code=403, detail="MFA is not configured for this account.")

    secret = admin_mfa.decrypt_totp_secret(admin_user.mfa_secret_enc)
    ok, _step = admin_mfa.verify_totp_with_replay_protection(
        db, admin_user, secret, req.otpCode, persist_step=True
    )
    if not ok:
        challenge.attempts += 1
        db.commit()
        admin_middleware.record_audit_log(
            db,
            admin_email=admin_user.email,
            admin_role="admin",
            action="MFA_VERIFY_FAILED",
            resource_type="admin_mfa",
            resource_id=challenge.challenge_id,
            ip_address=client_ip,
        )
        raise HTTPException(status_code=401, detail="Invalid or already used authenticator code.")

    if not admin_mfa.mark_challenge_consumed(db, challenge.challenge_id):
        raise HTTPException(status_code=401, detail="MFA challenge has already been used.")

    admin_middleware.clear_admin_rate_limit(f"mfa:{client_ip}")
    role_row = (
        db.query(admin_models.AdminRole)
        .filter(admin_models.AdminRole.id == admin_user.admin_role_id)
        .first()
    )
    return _issue_admin_session(
        db, request, admin_user, role_row, client_ip, audit_action="MFA_LOGIN_SUCCESS", mfa_verified=True
    )


@router.post("/auth/mfa/recovery")
def verify_mfa_recovery(
    req: MfaRecoveryRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Authenticates an mfa_verify challenge using a single-use recovery code."""
    client_ip = admin_middleware.get_client_ip(request)
    admin_middleware.check_admin_rate_limit(f"mfa:{client_ip}")

    challenge, err = admin_mfa.decode_and_load_challenge(
        db, req.challengeToken, expected_type="mfa_verify"
    )
    if err or not challenge:
        raise HTTPException(status_code=401, detail=err or "Invalid MFA challenge.")

    admin_user = (
        db.query(admin_models.AdminUser)
        .filter(admin_models.AdminUser.email == challenge.admin_email)
        .first()
    )
    if not admin_user or not admin_user.is_active or not admin_user.mfa_enabled:
        raise HTTPException(status_code=403, detail="MFA recovery is not available for this account.")

    if not admin_mfa.consume_recovery_code(db, admin_user.email, req.recoveryCode):
        challenge.attempts += 1
        db.commit()
        admin_middleware.record_audit_log(
            db,
            admin_email=admin_user.email,
            admin_role="admin",
            action="MFA_RECOVERY_FAILED",
            resource_type="admin_mfa",
            resource_id=challenge.challenge_id,
            ip_address=client_ip,
        )
        raise HTTPException(status_code=401, detail="Invalid or already used recovery code.")

    if not admin_mfa.mark_challenge_consumed(db, challenge.challenge_id):
        raise HTTPException(status_code=401, detail="MFA challenge has already been used.")

    admin_middleware.clear_admin_rate_limit(f"mfa:{client_ip}")
    role_row = (
        db.query(admin_models.AdminRole)
        .filter(admin_models.AdminRole.id == admin_user.admin_role_id)
        .first()
    )
    remaining = (
        db.query(admin_models.AdminRecoveryCode)
        .filter(
            admin_models.AdminRecoveryCode.admin_email == admin_user.email,
            admin_models.AdminRecoveryCode.used == 0,
        )
        .count()
    )
    resp = _issue_admin_session(
        db,
        request,
        admin_user,
        role_row,
        client_ip,
        audit_action="MFA_RECOVERY_LOGIN_SUCCESS",
        audit_details={"remainingRecoveryCodes": remaining},
        mfa_verified=True,
    )
    resp["remainingRecoveryCodes"] = remaining
    return resp


@router.post("/auth/mfa/recovery-codes/regenerate")
def regenerate_mfa_recovery_codes(
    req: MfaRegenerateCodesRequest,
    request: Request,
    admin_ctx: dict = Depends(admin_auth.require_admin_session),
    db: Session = Depends(get_db),
):
    """Regenerates single-use recovery codes after verifying current TOTP (invalidates old codes)."""
    client_ip = admin_middleware.get_client_ip(request)
    admin_middleware.check_admin_rate_limit(f"mfa:{client_ip}")

    admin_user = (
        db.query(admin_models.AdminUser)
        .filter(admin_models.AdminUser.email == admin_ctx["email"])
        .first()
    )
    if not admin_user or not admin_user.mfa_enabled or not admin_user.mfa_secret_enc:
        raise HTTPException(status_code=400, detail="MFA is not enabled on this account.")

    secret = admin_mfa.decrypt_totp_secret(admin_user.mfa_secret_enc)
    ok, _step = admin_mfa.verify_totp_with_replay_protection(
        db, admin_user, secret, req.otpCode, persist_step=True
    )
    if not ok:
        raise HTTPException(status_code=401, detail="Invalid 6-digit authenticator code.")

    codes = admin_mfa.replace_recovery_codes(db, admin_user.email)
    admin_middleware.record_audit_log(
        db,
        admin_email=admin_user.email,
        admin_role=admin_ctx["roleName"],
        action="MFA_RECOVERY_CODES_REGENERATED",
        resource_type="admin_mfa",
        resource_id=str(admin_user.id),
        ip_address=client_ip,
    )
    return {"success": True, "recoveryCodes": codes}


@router.get("/auth/session")
def get_admin_session(admin_ctx: dict = Depends(admin_auth.require_admin_session)):
    """Returns the current validated admin session and RBAC permissions."""
    return {"success": True, "admin": admin_ctx}


@router.post("/auth/logout")
def admin_logout(
    request: Request,
    admin_ctx: dict = Depends(admin_auth.require_admin_session),
    db: Session = Depends(get_db),
):
    """Revokes the caller's active admin session."""
    session_row = (
        db.query(admin_models.AdminSession)
        .filter(admin_models.AdminSession.session_id == admin_ctx["sessionId"])
        .first()
    )
    if session_row and not session_row.revoked:
        session_row.revoked = 1
        session_row.revoked_at = datetime.now(timezone.utc).isoformat()
        db.commit()

    admin_middleware.record_audit_log(
        db,
        admin_email=admin_ctx["email"],
        admin_role=admin_ctx["roleName"],
        action="LOGOUT",
        resource_type="admin_session",
        resource_id=admin_ctx["sessionId"],
        ip_address=admin_middleware.get_client_ip(request),
    )
    return {"success": True, "message": "Admin session terminated."}


@router.get("/dashboard/stats")
def get_admin_dashboard_stats(
    admin_ctx: dict = Depends(admin_auth.require_permission("dashboard:view")),
    db: Session = Depends(get_db),
):
    """Returns aggregated platform KPIs for the administration dashboard."""
    farmers = db.query(db_models.User).filter(db_models.User.role == "farmer").all()
    buyers = db.query(db_models.User).filter(db_models.User.role == "buyer").all()
    listings = db.query(db_models.Listing).all()
    orders = db.query(db_models.Order).all()
    soil_tests = db.query(db_models.SoilTestRequest).all()
    queries = db.query(db_models.SupportQuery).all()
    active_sessions = (
        db.query(admin_models.AdminSession)
        .filter(admin_models.AdminSession.revoked == 0)
        .count()
    )
    audit_count = db.query(admin_models.AdminAuditLog).count()

    return {
        "success": True,
        "stats": {
            "totalFarmers": len(farmers),
            "verifiedFarmers": sum(1 for f in farmers if f.status == "Verified"),
            "pendingFarmers": sum(1 for f in farmers if f.status == "Pending"),
            "totalBuyers": len(buyers),
            "totalListings": len(listings),
            "activeListings": sum(1 for l in listings if float(l.quantity_kg or 0) > 0),
            "totalOrders": len(orders),
            "totalOrderValue": sum(float(o.total_price or 0) for o in orders),
            "totalSoilTests": len(soil_tests),
            "pendingSoilTests": sum(1 for s in soil_tests if s.status in ("Submitted", "Pending")),
            "totalQueries": len(queries),
            "pendingQueries": sum(1 for q in queries if q.status == "Pending"),
            "activeAdminSessions": active_sessions,
            "auditLogEntries": audit_count,
        },
    }


@router.get("/roles")
def list_admin_roles(
    admin_ctx: dict = Depends(admin_auth.require_admin_session),
    db: Session = Depends(get_db),
):
    """Lists all RBAC admin roles and their permission matrices."""
    roles = db.query(admin_models.AdminRole).order_by(admin_models.AdminRole.id.asc()).all()
    return {"success": True, "roles": [r.to_dict() for r in roles]}


@router.get("/users")
def list_admin_users(
    admin_ctx: dict = Depends(admin_auth.require_permission("*")),
    db: Session = Depends(get_db),
):
    """Lists all administrator accounts and their assigned RBAC roles (Super Admin only)."""
    admins = db.query(admin_models.AdminUser).order_by(admin_models.AdminUser.id.asc()).all()
    roles = {r.id: r for r in db.query(admin_models.AdminRole).all()}
    return {
        "success": True,
        "users": [a.to_dict(roles.get(a.admin_role_id)) for a in admins],
    }


@router.post("/users")
def create_admin_user(
    req: CreateAdminUserRequest,
    request: Request,
    admin_ctx: dict = Depends(admin_auth.require_permission("*")),
    db: Session = Depends(get_db),
):
    """Invites or promotes an administrator with a specific RBAC role (Super Admin only)."""
    email_clean = req.email.strip().lower()
    if not email_clean or "@" not in email_clean:
        raise HTTPException(status_code=400, detail="Valid email address is required.")

    role_row = (
        db.query(admin_models.AdminRole)
        .filter(admin_models.AdminRole.name == req.roleName.strip())
        .first()
    )
    if not role_row:
        raise HTTPException(status_code=400, detail="Invalid admin role specified.")

    existing_admin = (
        db.query(admin_models.AdminUser)
        .filter(admin_models.AdminUser.email == email_clean)
        .first()
    )
    if existing_admin:
        raise HTTPException(status_code=400, detail="An administrator with this email already exists.")

    user_row = db.query(db_models.User).filter(db_models.User.email == email_clean).first()
    if not user_row:
        if not req.password or len(req.password) < 6:
            raise HTTPException(
                status_code=400,
                detail="Password (minimum 6 characters) is required when creating a new admin account.",
            )
        user_row = db_models.User(
            email=email_clean,
            name=req.name.strip() or email_clean.split("@")[0],
            password_hash=auth.hash_password(req.password),
            role="admin",
            status="Verified",
        )
        db.add(user_row)
        db.flush()

    new_admin = admin_models.AdminUser(
        email=email_clean,
        name=req.name.strip() or user_row.name,
        user_id=user_row.id,
        admin_role_id=role_row.id,
        is_active=1,
        invited_by=admin_ctx["email"],
    )
    db.add(new_admin)
    db.commit()
    db.refresh(new_admin)

    admin_middleware.record_audit_log(
        db,
        admin_email=admin_ctx["email"],
        admin_role=admin_ctx["roleName"],
        action="CREATE_ADMIN_USER",
        resource_type="admin_user",
        resource_id=str(new_admin.id),
        details={"targetEmail": email_clean, "assignedRole": role_row.name},
        ip_address=admin_middleware.get_client_ip(request),
    )

    return {"success": True, "user": new_admin.to_dict(role_row)}


@router.put("/users/{admin_user_id}")
def update_admin_user(
    admin_user_id: int,
    req: UpdateAdminUserRequest,
    request: Request,
    admin_ctx: dict = Depends(admin_auth.require_permission("*")),
    db: Session = Depends(get_db),
):
    """Updates an administrator's role or active status (Super Admin only)."""
    target = (
        db.query(admin_models.AdminUser)
        .filter(admin_models.AdminUser.id == admin_user_id)
        .first()
    )
    if not target:
        raise HTTPException(status_code=404, detail="Admin user not found.")

    if target.email == admin_ctx["email"] and req.isActive is False:
        raise HTTPException(status_code=400, detail="You cannot deactivate your own admin account.")

    if req.roleName is not None:
        role_row = (
            db.query(admin_models.AdminRole)
            .filter(admin_models.AdminRole.name == req.roleName.strip())
            .first()
        )
        if not role_row:
            raise HTTPException(status_code=400, detail="Invalid role name.")
        if target.email == admin_ctx["email"] and role_row.name != "super_admin":
            raise HTTPException(status_code=400, detail="You cannot demote your own Super Admin role.")
        target.admin_role_id = role_row.id

    if req.isActive is not None:
        target.is_active = 1 if req.isActive else 0
        if not req.isActive:
            # Revoke active sessions for deactivated admin
            db.query(admin_models.AdminSession).filter(
                admin_models.AdminSession.admin_email == target.email,
                admin_models.AdminSession.revoked == 0,
            ).update({"revoked": 1, "revoked_at": datetime.now(timezone.utc).isoformat()})

    if req.name is not None and req.name.strip():
        target.name = req.name.strip()

    db.commit()
    db.refresh(target)
    role_row = (
        db.query(admin_models.AdminRole)
        .filter(admin_models.AdminRole.id == target.admin_role_id)
        .first()
    )

    admin_middleware.record_audit_log(
        db,
        admin_email=admin_ctx["email"],
        admin_role=admin_ctx["roleName"],
        action="UPDATE_ADMIN_USER",
        resource_type="admin_user",
        resource_id=str(target.id),
        details={
            "targetEmail": target.email,
            "roleName": role_row.name if role_row else None,
            "isActive": bool(target.is_active),
        },
        ip_address=admin_middleware.get_client_ip(request),
    )

    return {"success": True, "user": target.to_dict(role_row)}


@router.get("/audit-log")
def get_audit_log(
    limit: int = Query(100, ge=1, le=500),
    action: Optional[str] = None,
    admin_ctx: dict = Depends(admin_auth.require_permission("audit:read")),
    db: Session = Depends(get_db),
):
    """Queries the administration audit trail."""
    query = db.query(admin_models.AdminAuditLog)
    if action:
        query = query.filter(admin_models.AdminAuditLog.action == action.strip())
    entries = query.order_by(admin_models.AdminAuditLog.id.desc()).limit(limit).all()
    return {"success": True, "logs": [e.to_dict() for e in entries]}


@router.get("/sessions")
def list_admin_sessions(
    limit: int = Query(50, ge=1, le=200),
    admin_ctx: dict = Depends(admin_auth.require_permission("sessions:read")),
    db: Session = Depends(get_db),
):
    """Lists active and recent admin portal sessions."""
    sessions = (
        db.query(admin_models.AdminSession)
        .order_by(admin_models.AdminSession.id.desc())
        .limit(limit)
        .all()
    )
    return {
        "success": True,
        "currentSessionId": admin_ctx["sessionId"],
        "sessions": [s.to_dict() for s in sessions],
    }


@router.post("/sessions/{session_id}/revoke")
def revoke_admin_session(
    session_id: str,
    request: Request,
    admin_ctx: dict = Depends(admin_auth.require_permission("*")),
    db: Session = Depends(get_db),
):
    """Revokes a specific admin session immediately (Super Admin only)."""
    session_row = (
        db.query(admin_models.AdminSession)
        .filter(admin_models.AdminSession.session_id == session_id)
        .first()
    )
    if not session_row:
        raise HTTPException(status_code=404, detail="Session not found.")

    session_row.revoked = 1
    session_row.revoked_at = datetime.now(timezone.utc).isoformat()
    db.commit()

    admin_middleware.record_audit_log(
        db,
        admin_email=admin_ctx["email"],
        admin_role=admin_ctx["roleName"],
        action="REVOKE_SESSION",
        resource_type="admin_session",
        resource_id=session_id,
        details={"targetEmail": session_row.admin_email},
        ip_address=admin_middleware.get_client_ip(request),
    )

    return {"success": True, "message": "Session revoked."}
