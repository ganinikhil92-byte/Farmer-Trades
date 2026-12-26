"""
Farmer Trades — Administration Middleware Helpers.
Provides login rate limiting, client IP extraction, and audit log recording.
"""

import time
import math
import json
from collections import defaultdict, deque
from typing import Optional, Dict, Deque
from fastapi import Request, HTTPException, status
from sqlalchemy.orm import Session
import admin_models


# Sliding-window in-memory rate limit store: ip -> deque[timestamps]
_login_attempts: Dict[str, Deque[float]] = defaultdict(deque)


def get_client_ip(request: Optional[Request]) -> str:
    """Extracts client IP honoring X-Forwarded-For behind Render's proxy."""
    if not request:
        return "unknown"
    forwarded = request.headers.get("x-forwarded-for", "").strip()
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def check_admin_rate_limit(
    client_ip: str,
    max_attempts: int = 10,
    window_seconds: int = 300,
) -> None:
    """Blocks excessive admin login attempts from the same IP."""
    now = time.time()
    bucket = _login_attempts[client_ip]
    while bucket and (now - bucket[0]) > window_seconds:
        bucket.popleft()
    if len(bucket) >= max_attempts:
        retry_after = max(1, int(math.ceil(window_seconds - (now - bucket[0]))))
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many admin login attempts. Please wait 5 minutes and try again.",
            headers={"Retry-After": str(retry_after)},
        )
    bucket.append(now)


def clear_admin_rate_limit(client_ip: str) -> None:
    """Clears rate-limit counter after a successful login."""
    _login_attempts.pop(client_ip, None)


def record_audit_log(
    db: Session,
    admin_email: str,
    admin_role: str,
    action: str,
    resource_type: str = "",
    resource_id: str = "",
    details: Optional[dict] = None,
    ip_address: str = "",
) -> None:
    """Persists an immutable audit trail entry for an administrative action."""
    try:
        entry = admin_models.AdminAuditLog(
            admin_email=admin_email,
            admin_role=admin_role,
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id) if resource_id is not None else "",
            details=json.dumps(details or {}),
            ip_address=ip_address,
        )
        db.add(entry)
        db.commit()
    except Exception as exc:
        db.rollback()
        print(f"[Admin Audit Log Error] {exc}")
