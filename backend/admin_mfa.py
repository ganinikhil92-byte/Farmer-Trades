"""
Farmer Trades — Administrator Multi-Factor Authentication (TOTP & Recovery Codes).
Uses PyOTP (RFC 6238 SHA-1, 6 digits, 30s period) and AES-256-GCM encryption at rest.
"""

import base64
import hashlib
import hmac
import io
import os
import secrets
import time
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Tuple

import jwt
import pyotp
import qrcode
import qrcode.image.svg
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy import text
from sqlalchemy.orm import Session

import admin_models
from config import settings


MANDATORY_MFA_ROLES = {"super_admin", "admin"}
MFA_CHALLENGE_AUDIENCE = "admin_mfa_challenge"
MAX_CHALLENGE_ATTEMPTS = 5
RECOVERY_CODE_COUNT = 10
RECOVERY_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # Unambiguous characters


def _get_encryption_key() -> bytes:
    """Derives a 32-byte AES-256 key from ADMIN_MFA_ENCRYPTION_KEY (or fallback HKDF from JWT_SECRET)."""
    raw = (settings.ADMIN_MFA_ENCRYPTION_KEY or "").strip()
    if raw:
        try:
            decoded = base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4))
            if len(decoded) == 32:
                return decoded
        except Exception:
            pass
        return hashlib.sha256(raw.encode("utf-8")).digest()
    return hashlib.sha256(f"mfa:{settings.JWT_SECRET}".encode("utf-8")).digest()


def encrypt_totp_secret(secret: str) -> str:
    """Encrypts a base32 TOTP secret using AES-256-GCM."""
    key = _get_encryption_key()
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)
    ciphertext = aesgcm.encrypt(nonce, secret.encode("utf-8"), None)
    return "v1:" + base64.urlsafe_b64encode(nonce + ciphertext).decode("ascii")


def decrypt_totp_secret(encrypted: str) -> str:
    """Decrypts an AES-256-GCM encrypted TOTP secret."""
    if not encrypted or not encrypted.startswith("v1:"):
        raise ValueError("Invalid encrypted TOTP secret format.")
    payload = base64.urlsafe_b64decode(encrypted[3:].encode("ascii"))
    if len(payload) < 13:
        raise ValueError("Corrupted encrypted TOTP secret.")
    nonce, ciphertext = payload[:12], payload[12:]
    aesgcm = AESGCM(_get_encryption_key())
    return aesgcm.decrypt(nonce, ciphertext, None).decode("utf-8")


def generate_totp_secret() -> str:
    """Generates a cryptographically random base32 TOTP secret via PyOTP."""
    return pyotp.random_base32()


def get_provisioning_uri(secret: str, email: str) -> str:
    """Builds an otpauth:// provisioning URI compatible with Google/Microsoft Authenticator."""
    totp = pyotp.TOTP(secret, digits=6, interval=30)
    return totp.provisioning_uri(name=email, issuer_name="Farmer Trades Admin")


def generate_qr_svg_data_uri(provisioning_uri: str) -> str:
    """Generates a base64 SVG data URI for the TOTP provisioning QR code."""
    factory = qrcode.image.svg.SvgPathImage
    img = qrcode.make(provisioning_uri, image_factory=factory, box_size=10, border=2)
    buf = io.BytesIO()
    img.save(buf)
    b64_svg = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/svg+xml;base64,{b64_svg}"


def verify_totp_with_replay_protection(
    db: Session,
    admin_user: admin_models.AdminUser,
    secret: str,
    otp_code: str,
    persist_step: bool = True,
) -> Tuple[bool, Optional[int]]:
    """
    Verifies a 6-digit TOTP code against `secret` with ±1 step window (30s period)
    and atomic server-side replay protection via `mfa_last_totp_step`.
    """
    clean_code = (otp_code or "").strip().replace(" ", "")
    if len(clean_code) != 6 or not clean_code.isdigit():
        return False, None

    totp = pyotp.TOTP(secret, digits=6, interval=30)
    now_ts = int(time.time())
    current_step = now_ts // 30

    matched_step: Optional[int] = None
    for offset in (0, -1, 1):
        candidate_step = current_step + offset
        expected = totp.at(candidate_step * 30)
        if hmac.compare_digest(clean_code, expected):
            matched_step = candidate_step
            break

    if matched_step is None:
        return False, None

    if admin_user.mfa_last_totp_step is not None and matched_step <= admin_user.mfa_last_totp_step:
        # Replay attempt: this TOTP step (or a newer one) was already accepted
        return False, None

    if persist_step:
        result = db.execute(
            text(
                "UPDATE admin_users SET mfa_last_totp_step = :step "
                "WHERE id = :uid AND (mfa_last_totp_step IS NULL OR mfa_last_totp_step < :step)"
            ),
            {"step": matched_step, "uid": admin_user.id},
        )
        db.commit()
        if result.rowcount != 1:
            return False, None
        db.refresh(admin_user)

    return True, matched_step


def generate_recovery_codes(count: int = RECOVERY_CODE_COUNT) -> List[str]:
    """Generates cryptographically secure single-use recovery codes (XXXX-XXXX)."""
    codes: List[str] = []
    for _ in range(count):
        part1 = "".join(secrets.choice(RECOVERY_ALPHABET) for _ in range(4))
        part2 = "".join(secrets.choice(RECOVERY_ALPHABET) for _ in range(4))
        codes.append(f"{part1}-{part2}")
    return codes


def hash_recovery_code(raw_code: str) -> str:
    """Computes keyed HMAC-SHA256 hash of a normalized recovery code."""
    normalized = (raw_code or "").strip().upper().replace("-", "").replace(" ", "")
    return hmac.new(_get_encryption_key(), normalized.encode("utf-8"), hashlib.sha256).hexdigest()


def replace_recovery_codes(db: Session, admin_email: str) -> List[str]:
    """Invalidates all prior recovery codes for `admin_email` and issues fresh ones."""
    db.query(admin_models.AdminRecoveryCode).filter(
        admin_models.AdminRecoveryCode.admin_email == admin_email
    ).delete()
    plaintext_codes = generate_recovery_codes()
    now_iso = datetime.now(timezone.utc).isoformat()
    for code in plaintext_codes:
        db.add(
            admin_models.AdminRecoveryCode(
                admin_email=admin_email,
                code_hash=hash_recovery_code(code),
                used=0,
                created_at=now_iso,
            )
        )
    db.commit()
    return plaintext_codes


def consume_recovery_code(db: Session, admin_email: str, raw_code: str) -> bool:
    """Atomically consumes a single-use recovery code; returns True only if valid and unused."""
    normalized = (raw_code or "").strip().upper().replace("-", "").replace(" ", "")
    if len(normalized) < 8:
        return False
    digest = hash_recovery_code(normalized)
    now_iso = datetime.now(timezone.utc).isoformat()
    result = db.execute(
        text(
            "UPDATE admin_recovery_codes SET used = 1, used_at = :now "
            "WHERE admin_email = :email AND code_hash = :h AND used = 0"
        ),
        {"now": now_iso, "email": admin_email, "h": digest},
    )
    db.commit()
    return result.rowcount == 1


def create_mfa_challenge(
    db: Session,
    admin_email: str,
    challenge_type: str,
    ttl_minutes: int = 5,
) -> str:
    """Creates a short-lived, single-use MFA challenge and returns its signed challenge JWT."""
    challenge_id = secrets.token_urlsafe(24)
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=ttl_minutes)

    db.add(
        admin_models.AdminMfaChallenge(
            challenge_id=challenge_id,
            admin_email=admin_email,
            challenge_type=challenge_type,
            attempts=0,
            expires_at=expires_at.isoformat(),
            consumed=0,
            created_at=now.isoformat(),
        )
    )
    db.commit()

    payload = {
        "sub": admin_email,
        "email": admin_email,
        "cid": challenge_id,
        "ctype": challenge_type,
        "aud": MFA_CHALLENGE_AUDIENCE,
        "iat": now,
        "exp": expires_at,
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_and_load_challenge(
    db: Session,
    challenge_token: str,
    expected_type: Optional[str] = None,
) -> Tuple[Optional[admin_models.AdminMfaChallenge], Optional[str]]:
    """Validates a challenge JWT and loads the active, unconsumed AdminMfaChallenge row."""
    if not challenge_token:
        return None, "MFA challenge token is required."
    try:
        payload = jwt.decode(
            challenge_token.strip(),
            settings.JWT_SECRET,
            audience=MFA_CHALLENGE_AUDIENCE,
            algorithms=[settings.JWT_ALGORITHM],
        )
    except jwt.ExpiredSignatureError:
        return None, "MFA challenge has expired. Please sign in again."
    except Exception:
        return None, "Invalid MFA challenge token."

    cid = payload.get("cid")
    email = (payload.get("email") or "").strip().lower()
    ctype = payload.get("ctype")
    if not cid or not email or (expected_type and ctype != expected_type):
        return None, "Invalid MFA challenge context."

    row = (
        db.query(admin_models.AdminMfaChallenge)
        .filter(
            admin_models.AdminMfaChallenge.challenge_id == cid,
            admin_models.AdminMfaChallenge.admin_email == email,
        )
        .first()
    )
    if not row:
        return None, "MFA challenge not found."
    if row.consumed:
        return None, "MFA challenge has already been used."
    if row.attempts >= MAX_CHALLENGE_ATTEMPTS:
        return None, "Too many failed MFA attempts for this challenge. Please sign in again."

    try:
        exp_dt = datetime.fromisoformat(row.expires_at)
        if exp_dt.tzinfo is None:
            exp_dt = exp_dt.replace(tzinfo=timezone.utc)
        if datetime.now(timezone.utc) > exp_dt:
            return None, "MFA challenge has expired. Please sign in again."
    except ValueError:
        return None, "Invalid MFA challenge expiry."

    return row, None


def mark_challenge_consumed(db: Session, challenge_id: str) -> bool:
    """Atomically marks an MFA challenge as consumed so it cannot be reused."""
    result = db.execute(
        text("UPDATE admin_mfa_challenges SET consumed = 1 WHERE challenge_id = :cid AND consumed = 0"),
        {"cid": challenge_id},
    )
    db.commit()
    return result.rowcount == 1
