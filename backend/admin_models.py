"""
Farmer Trades — Administration Portal Database Models & RBAC Seeding.
Defines admin_roles, admin_users, admin_sessions, and admin_audit_log tables
without altering existing farmer/buyer marketplace tables.
"""

import json
from datetime import datetime, timezone
from typing import Optional, List
from sqlalchemy.orm import Mapped, mapped_column, Session
from sqlalchemy import String, Integer, Text, ForeignKey
from database import Base


DEFAULT_ADMIN_ROLES = [
    {
        "name": "super_admin",
        "display_name": "Super Admin",
        "description": "Full platform ownership, admin user management, RBAC, and session control.",
        "permissions": ["*"],
    },
    {
        "name": "admin",
        "display_name": "Admin",
        "description": "Operational administrator across farmers, buyers, marketplace, and audit logs.",
        "permissions": [
            "dashboard:view",
            "farmers:read",
            "farmers:write",
            "buyers:read",
            "buyers:write",
            "produce:read",
            "produce:write",
            "listings:read",
            "listings:write",
            "orders:read",
            "orders:write",
            "soil_tests:read",
            "soil_tests:write",
            "queries:read",
            "queries:write",
            "audit:read",
            "sessions:read",
        ],
    },
    {
        "name": "marketplace_manager",
        "display_name": "Marketplace Manager",
        "description": "Manages produce catalog, market prices, farmer listings, and buyer orders.",
        "permissions": [
            "dashboard:view",
            "farmers:read",
            "buyers:read",
            "produce:read",
            "produce:write",
            "listings:read",
            "listings:write",
            "orders:read",
            "orders:write",
        ],
    },
    {
        "name": "support_admin",
        "display_name": "Support Admin",
        "description": "Handles farmer/buyer support queries, soil test coordination, and order lookups.",
        "permissions": [
            "dashboard:view",
            "farmers:read",
            "buyers:read",
            "queries:read",
            "queries:write",
            "soil_tests:read",
            "soil_tests:write",
            "orders:read",
        ],
    },
]


class AdminRole(Base):
    __tablename__ = "admin_roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    permissions: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    created_at: Mapped[str] = mapped_column(
        String(50), default=lambda: datetime.now(timezone.utc).isoformat()
    )

    def get_permissions(self) -> List[str]:
        try:
            parsed = json.loads(self.permissions or "[]")
            return parsed if isinstance(parsed, list) else []
        except Exception:
            return []

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "displayName": self.display_name,
            "description": self.description or "",
            "permissions": self.get_permissions(),
            "createdAt": self.created_at,
        }


class AdminUser(Base):
    __tablename__ = "admin_users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    user_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    admin_role_id: Mapped[int] = mapped_column(Integer, ForeignKey("admin_roles.id"), nullable=False)
    is_active: Mapped[int] = mapped_column(Integer, default=1)
    invited_by: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    last_login: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    mfa_enabled: Mapped[int] = mapped_column(Integer, default=0)
    mfa_secret_enc: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    mfa_pending_secret_enc: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    mfa_last_totp_step: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    mfa_enrolled_at: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    created_at: Mapped[str] = mapped_column(
        String(50), default=lambda: datetime.now(timezone.utc).isoformat()
    )

    def to_dict(self, role: Optional[AdminRole] = None) -> dict:
        return {
            "id": self.id,
            "email": self.email,
            "name": self.name,
            "userId": self.user_id,
            "adminRoleId": self.admin_role_id,
            "roleName": role.name if role else None,
            "roleDisplayName": role.display_name if role else None,
            "permissions": role.get_permissions() if role else [],
            "isActive": bool(self.is_active),
            "invitedBy": self.invited_by,
            "lastLogin": self.last_login,
            "mfaEnabled": bool(self.mfa_enabled),
            "createdAt": self.created_at,
        }


class AdminSession(Base):
    __tablename__ = "admin_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    admin_email: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    role_name: Mapped[str] = mapped_column(String(50), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    ip_address: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    created_at: Mapped[str] = mapped_column(
        String(50), default=lambda: datetime.now(timezone.utc).isoformat()
    )
    expires_at: Mapped[str] = mapped_column(String(50), nullable=False)
    revoked: Mapped[int] = mapped_column(Integer, default=0)
    revoked_at: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "sessionId": self.session_id,
            "adminEmail": self.admin_email,
            "roleName": self.role_name,
            "ipAddress": self.ip_address or "",
            "userAgent": self.user_agent or "",
            "createdAt": self.created_at,
            "expiresAt": self.expires_at,
            "revoked": bool(self.revoked),
            "revokedAt": self.revoked_at,
        }


class AdminAuditLog(Base):
    __tablename__ = "admin_audit_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    admin_email: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    admin_role: Mapped[str] = mapped_column(String(50), nullable=False)
    action: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    resource_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    resource_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ip_address: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    timestamp: Mapped[str] = mapped_column(
        String(50), index=True, default=lambda: datetime.now(timezone.utc).isoformat()
    )

    def to_dict(self) -> dict:
        parsed_details = {}
        if self.details:
            try:
                parsed_details = json.loads(self.details)
            except Exception:
                parsed_details = {"raw": self.details}
        return {
            "id": self.id,
            "adminEmail": self.admin_email,
            "adminRole": self.admin_role,
            "action": self.action,
            "resourceType": self.resource_type or "",
            "resourceId": self.resource_id or "",
            "details": parsed_details,
            "ipAddress": self.ip_address or "",
            "timestamp": self.timestamp,
        }


class AdminMfaChallenge(Base):
    __tablename__ = "admin_mfa_challenges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    challenge_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    admin_email: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    challenge_type: Mapped[str] = mapped_column(String(32), nullable=False)  # 'mfa_verify' | 'mfa_enroll'
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    expires_at: Mapped[str] = mapped_column(String(50), nullable=False)
    consumed: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[str] = mapped_column(
        String(50), default=lambda: datetime.now(timezone.utc).isoformat()
    )


class AdminRecoveryCode(Base):
    __tablename__ = "admin_recovery_codes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    admin_email: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    code_hash: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    used: Mapped[int] = mapped_column(Integer, default=0)
    used_at: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    created_at: Mapped[str] = mapped_column(
        String(50), default=lambda: datetime.now(timezone.utc).isoformat()
    )


def seed_admin_rbac(db: Session) -> None:
    """Seeds default RBAC roles and ensures the initial platform owner is Super Admin."""
    import db_models
    from config import settings

    role_map = {}
    for role_def in DEFAULT_ADMIN_ROLES:
        existing_role = db.query(AdminRole).filter(AdminRole.name == role_def["name"]).first()
        if not existing_role:
            existing_role = AdminRole(
                name=role_def["name"],
                display_name=role_def["display_name"],
                description=role_def["description"],
                permissions=json.dumps(role_def["permissions"]),
            )
            db.add(existing_role)
            db.flush()
        role_map[role_def["name"]] = existing_role

    owner_email = (settings.ADMIN_INITIAL_EMAIL or "nikhilgani987@gmail.com").strip().lower()
    if owner_email:
        owner_admin = db.query(AdminUser).filter(AdminUser.email == owner_email).first()
        if not owner_admin:
            linked_user = db.query(db_models.User).filter(db_models.User.email == owner_email).first()
            owner_admin = AdminUser(
                email=owner_email,
                name=linked_user.name if linked_user else "Platform Owner",
                user_id=linked_user.id if linked_user else None,
                admin_role_id=role_map["super_admin"].id,
                is_active=1,
                invited_by="system_seed",
            )
            db.add(owner_admin)

    db.commit()
