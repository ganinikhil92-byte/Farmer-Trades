"""
Farmer Trades — Central Configuration & Security Settings
Reads all sensitive credentials and security parameters from backend/.env.
"""

import base64
import hashlib
import os
from typing import List, Optional
from dotenv import load_dotenv

# Explicitly load backend/.env using absolute path
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
DOTENV_PATH = os.path.join(BACKEND_DIR, ".env")
load_dotenv(dotenv_path=DOTENV_PATH, override=True)

_REPO_DEFAULT_JWT_SECRET = "c8d92f7a4e61b3058a90d81e345fc219760a5d4e1293b745f62089c1e7a3b4d2"
_LEGACY_DEFAULT_ADMIN_PW_SHA256 = "080bad9c773282cbcc2a6a10580a0b6c3650b3b80983190ba36876404b964d96"


class Settings:
    # Environment & Server
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development").strip()
    PORT: int = int(os.getenv("PORT", "8000"))

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{os.path.join(BACKEND_DIR, 'agro_trades.db')}").strip()

    # JWT Authentication & Session Security
    JWT_SECRET: str = os.getenv("JWT_SECRET", _REPO_DEFAULT_JWT_SECRET).strip()
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256").strip()
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", str(60 * 24 * 7)))

    # Razorpay Payment Gateway
    RAZORPAY_KEY_ID: str = os.getenv("RAZORPAY_KEY_ID", "").strip()
    RAZORPAY_KEY_SECRET: str = os.getenv("RAZORPAY_KEY_SECRET", "").strip()

    # SMTP Real Email OTP Delivery
    SMTP_HOST: str = os.getenv("SMTP_HOST", "smtp.gmail.com").strip()
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER: str = os.getenv("SMTP_USER", "").strip()
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "").strip()
    SMTP_FROM: str = os.getenv("SMTP_FROM", "Karnataka Agro Trades <nikhilgani987@gmail.com>").strip()

    # AI & LLM APIs
    NVIDIA_API_KEY: str = os.getenv("NVIDIA_API_KEY", "").strip()
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()

    # Firebase Admin SDK Credentials
    FIREBASE_PROJECT_ID: str = os.getenv("FIREBASE_PROJECT_ID", "farmers-trades").strip()
    FIREBASE_SERVICE_ACCOUNT_KEY: str = os.getenv("FIREBASE_SERVICE_ACCOUNT_KEY", "firebase-key.json").strip()

    # Initial Admin Seed
    ADMIN_INITIAL_EMAIL: str = os.getenv("ADMIN_INITIAL_EMAIL", "nikhilgani987@gmail.com").strip()
    ADMIN_INITIAL_PASSWORD: str = os.getenv("ADMIN_INITIAL_PASSWORD", "").strip()
    ADMIN_MFA_ENCRYPTION_KEY: str = os.getenv("ADMIN_MFA_ENCRYPTION_KEY", "").strip()

    def current_environment(self) -> str:
        return os.getenv("ENVIRONMENT", self.ENVIRONMENT).strip().lower()

    def is_production(self) -> bool:
        return self.current_environment() in ("production", "prod")

    def is_development(self) -> bool:
        return self.current_environment() == "development"

    def validate_production_config(self) -> List[str]:
        """Validates mandatory production security settings and returns any violations."""
        errors: List[str] = []
        jwt_secret = os.getenv("JWT_SECRET", self.JWT_SECRET).strip()
        if not jwt_secret or len(jwt_secret) < 32 or jwt_secret == _REPO_DEFAULT_JWT_SECRET:
            errors.append("JWT_SECRET must be a unique >=32-char secret in production (not repo default).")

        mfa_key = os.getenv("ADMIN_MFA_ENCRYPTION_KEY", self.ADMIN_MFA_ENCRYPTION_KEY).strip()
        if not mfa_key:
            errors.append("ADMIN_MFA_ENCRYPTION_KEY must be set in production.")
        else:
            try:
                decoded = base64.urlsafe_b64decode(mfa_key + "=" * (-len(mfa_key) % 4))
                if len(decoded) != 32:
                    errors.append("ADMIN_MFA_ENCRYPTION_KEY must decode to 32 bytes.")
            except Exception:
                errors.append("ADMIN_MFA_ENCRYPTION_KEY is not valid base64.")

        admin_pw = os.getenv("ADMIN_INITIAL_PASSWORD", self.ADMIN_INITIAL_PASSWORD).strip()
        admin_pw_hash = hashlib.sha256(admin_pw.encode("utf-8")).hexdigest() if admin_pw else ""
        if not admin_pw or admin_pw_hash == _LEGACY_DEFAULT_ADMIN_PW_SHA256:
            errors.append("ADMIN_INITIAL_PASSWORD must be rotated from the repo default in production.")

        cors_origins = os.getenv("CORS_ALLOWED_ORIGINS", "").strip()
        if not cors_origins or "*" in cors_origins:
            errors.append("CORS_ALLOWED_ORIGINS must list explicit origins without '*' in production.")

        rzp_id = os.getenv("RAZORPAY_KEY_ID", self.RAZORPAY_KEY_ID).strip()
        rzp_sec = os.getenv("RAZORPAY_KEY_SECRET", self.RAZORPAY_KEY_SECRET).strip()
        if not rzp_id or not rzp_sec:
            errors.append("RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET must be configured in production.")

        if os.getenv("DISABLE_RATE_LIMITS", "").strip().lower() == "true":
            errors.append("DISABLE_RATE_LIMITS must not be enabled in production.")

        return errors

    def get_firebase_cred_path(self) -> Optional[str]:
        """Resolves the service account JSON key file path."""
        if not self.FIREBASE_SERVICE_ACCOUNT_KEY:
            return None
        candidate = os.path.join(BACKEND_DIR, self.FIREBASE_SERVICE_ACCOUNT_KEY)
        if os.path.exists(candidate):
            return candidate
        if os.path.exists(self.FIREBASE_SERVICE_ACCOUNT_KEY):
            return self.FIREBASE_SERVICE_ACCOUNT_KEY
        return None


settings = Settings()
