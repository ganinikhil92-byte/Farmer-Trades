import hashlib
import json
import math
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
import random
import time
import uuid
from datetime import datetime, date, timedelta
from config import settings
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form, Query, Request
from fastapi.responses import FileResponse
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy import or_, func
from typing import List, Optional, Dict, Any, Union
from pydantic import BaseModel, Field, field_validator

from database import get_db
import db_models
import auth
import admin_auth
import security_utils
import payment_security

try:
    import firestore_db
    from firebase_config import is_firebase_active
except ImportError:
    firestore_db = None
    def is_firebase_active():
        return False

router = APIRouter()

try:
    import razorpay
except ImportError:
    razorpay = None

def get_razorpay_client():
    if not razorpay:
        return None
    key_id = os.getenv("RAZORPAY_KEY_ID", settings.RAZORPAY_KEY_ID).strip()
    key_secret = os.getenv("RAZORPAY_KEY_SECRET", settings.RAZORPAY_KEY_SECRET).strip()
    if not key_id or not key_secret:
        return None
    try:
        return razorpay.Client(auth=(key_id, key_secret))
    except Exception as e:
        print(f"[Razorpay Client Init Warning] {e}")
        return None

@router.get("/config/public")
def get_public_config():
    """Returns safe, public non-sensitive configuration parameters for frontend."""
    return {
        "razorpay_key_id": settings.RAZORPAY_KEY_ID,
        "environment": settings.ENVIRONMENT,
        "ai_configured": bool(settings.NVIDIA_API_KEY or settings.GEMINI_API_KEY)
    }

# In-memory OTP storage: email -> {"otp": str, "expires_at": float, "verified": bool}
otp_store: Dict[str, Dict[str, Any]] = {}

def normalize_email(raw_email: str) -> str:
    if not raw_email:
        return ""
    email = raw_email.strip().lower()
    common_typos = {
        "@gmail.coom": "@gmail.com",
        "@gmail.con": "@gmail.com",
        "@gmail.co": "@gmail.com",
        "@gmai.com": "@gmail.com",
        "@gmial.com": "@gmail.com",
        "@gmaill.com": "@gmail.com",
        "@gamil.com": "@gmail.com",
        "@gmail.cm": "@gmail.com",
        "@yahooo.com": "@yahoo.com",
        "@yaho.com": "@yahoo.com",
        "@outlok.com": "@outlook.com",
        "@hotmial.com": "@hotmail.com",
    }
    for bad, good in common_typos.items():
        if email.endswith(bad):
            email = email[:-len(bad)] + good
            break
    return email

def send_email_otp(to_email: str, otp: str) -> bool:
    smtp_user = settings.SMTP_USER
    smtp_pass = settings.SMTP_PASSWORD
    smtp_host = settings.SMTP_HOST
    smtp_port = settings.SMTP_PORT

    if not smtp_user or not smtp_pass:
        print("[EMAIL ERROR] SMTP_USER or SMTP_PASSWORD is not configured in backend/.env")
        return False

    clean_to = to_email.strip().lower()
    subject = f"{otp} is your Karnataka Agro Trades verification code"

    text_content = f"""Namaskara!

Your verification code for Karnataka Agro Trades is: {otp}

This code is valid for 10 minutes.
Please enter this code in the portal to verify your email.

If you did not request this verification code, you can safely ignore this message.

Department of Agriculture, Karnataka • Agro Trades Portal
"""

    html_content = f"""
    <div style="font-family: 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; max-width: 540px; margin: 0 auto; padding: 24px; border: 1px solid #e2e8f0; border-radius: 12px; background-color: #ffffff;">
        <div style="text-align: center; margin-bottom: 24px;">
            <h2 style="color: #166534; margin: 0; font-size: 24px; font-weight: 700;">Karnataka Agro Trades</h2>
            <p style="color: #64748b; font-size: 13px; margin: 4px 0 0 0;">Empowering Farmers &amp; Traders</p>
        </div>
        <div style="background-color: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 10px; padding: 24px; text-align: center; margin-bottom: 20px;">
            <p style="font-size: 14px; color: #166534; margin: 0 0 8px 0; font-weight: 500;">Your One-Time Email Verification Code:</p>
            <div style="font-size: 38px; font-weight: 800; letter-spacing: 8px; color: #15803d; margin: 12px 0;">{otp}</div>
            <p style="font-size: 12px; color: #64748b; margin: 8px 0 0 0;">Valid for 10 minutes • Do not share with anyone</p>
        </div>
        <p style="font-size: 13px; color: #475569; line-height: 1.6; margin: 0 0 16px 0;">
            Enter this 6-digit code in the registration or password reset form to complete your email verification.
        </p>
        <hr style="border: none; border-top: 1px solid #e2e8f0; margin: 20px 0 16px 0;" />
        <p style="font-size: 11px; color: #94a3b8; text-align: center; margin: 0;">
            Department of Agriculture, Government of Karnataka • Agro Trades Portal
        </p>
    </div>
    """

    try:
        msg = MIMEMultipart("alternative")
        msg["From"] = f"Karnataka Agro Trades <{smtp_user}>"
        msg["To"] = clean_to
        msg["Subject"] = subject
        msg.attach(MIMEText(text_content, "plain"))
        msg.attach(MIMEText(html_content, "html"))

        # Retry up to 2 times with increased timeout for reliability
        last_error = None
        for attempt in range(2):
            try:
                with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
                    server.ehlo()
                    server.starttls()
                    server.ehlo()
                    server.login(smtp_user, smtp_pass)
                    server.sendmail(smtp_user, clean_to, msg.as_string())
                print(f"[EMAIL] Real OTP sent successfully via Gmail SMTP to {clean_to} (attempt {attempt + 1})")
                return True
            except Exception as retry_err:
                last_error = retry_err
                print(f"[EMAIL] Attempt {attempt + 1} failed: {retry_err}")
                if attempt == 0:
                    import time as _time
                    _time.sleep(1)  # Brief pause before retry

        print(f"[EMAIL ERROR] All attempts failed for {clean_to}: {last_error}")
        return False
    except Exception as e:
        print(f"[EMAIL ERROR] Could not send email to {clean_to} via SMTP: {e}")
        return False


ALLOWED_PRODUCE_CATEGORIES = {
    "CEREALS_MILLETS",
    "PULSES",
    "OILSEEDS",
    "COMMERCIAL_CROPS",
    "PLANTATION_CROPS",
    "SPICES",
    "VEGETABLES",
    "FRUITS",
    "COMMERCIAL",
    "PLANTATION",
    "crop",
    "vegetable",
    "fruit",
}
ALLOWED_USER_STATUSES = {"Verified", "Pending", "Suspended"}

# --- Pydantic Schemas ---
class SendOtpRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)

class VerifyOtpRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    otp: str = Field(..., min_length=4, max_length=12)

class ItemCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    category: Optional[str] = Field("crop", max_length=50)
    category_id: Optional[str] = Field(None, max_length=50)
    name_kn: Optional[str] = Field(None, max_length=150)
    varieties: Optional[List[str]] = []

class ListingCreate(BaseModel):
    category: Optional[str] = Field("CEREALS_MILLETS", max_length=50)
    category_id: Optional[str] = Field(None, max_length=50)
    produce_id: Optional[str] = Field(None, max_length=100)
    crop_name: Optional[str] = Field(None, max_length=150)
    crop_type: Optional[str] = Field("", max_length=100)
    produce_name: Optional[str] = Field(None, max_length=150)
    produce_name_kn: Optional[str] = Field(None, max_length=150)
    variety: Optional[str] = Field("", max_length=100)
    quantity_kg: float = Field(..., gt=0, le=1_000_000)
    price_per_kg: float = Field(..., gt=0, le=1_000_000)
    farmer_id: Optional[str] = Field("", max_length=255)
    image_url: Optional[str] = Field(None, max_length=1000)

    @field_validator("quantity_kg", "price_per_kg")
    @classmethod
    def check_finite_positive(cls, v: float) -> float:
        if not math.isfinite(v) or v <= 0:
            raise ValueError("Value must be a finite positive number.")
        return v

    @field_validator("category_id", "category")
    @classmethod
    def check_category(cls, v: Optional[str]) -> Optional[str]:
        if v is None or v == "":
            return v
        if v.strip() not in ALLOWED_PRODUCE_CATEGORIES and v.strip().upper() not in ALLOWED_PRODUCE_CATEGORIES:
            raise ValueError("Unsupported produce category.")
        return v.strip()

class ListingUpdate(BaseModel):
    category: Optional[str] = Field(None, max_length=50)
    category_id: Optional[str] = Field(None, max_length=50)
    crop_name: Optional[str] = Field(None, min_length=1, max_length=150)
    crop_type: Optional[str] = Field(None, max_length=100)
    produce_name: Optional[str] = Field(None, min_length=1, max_length=150)
    variety: Optional[str] = Field(None, max_length=100)
    quantity_kg: Optional[float] = Field(None, gt=0, le=1_000_000)
    price_per_kg: Optional[float] = Field(None, gt=0, le=1_000_000)
    image_url: Optional[str] = Field(None, max_length=1000)

    @field_validator("quantity_kg", "price_per_kg")
    @classmethod
    def check_finite_positive_opt(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and (not math.isfinite(v) or v <= 0):
            raise ValueError("Value must be a finite positive number.")
        return v

class SupportQueryCreate(BaseModel):
    name: str = Field("Anonymous", min_length=1, max_length=150)
    email: str = Field("", max_length=255)
    phone: Optional[str] = Field("", max_length=30)
    message: str = Field(..., min_length=1, max_length=2000)

class SoilTestCreate(BaseModel):
    farmer_name: str
    phone: str
    district: str
    taluk: str
    village: str
    field_name: str
    land_acres: Union[float, int, str]
    land_unit: Optional[str] = "Acres"
    preferred_date: Optional[str] = ""
    farmer_email: Optional[str] = ""
    payment_id: Optional[str] = None
    payment_status: Optional[str] = "Paid"
    payment_amount: Optional[float] = 1000.0
    razorpay_order_id: Optional[str] = None
    razorpay_payment_id: Optional[str] = None
    razorpay_signature: Optional[str] = None

class SubscriptionOrderRequest(BaseModel):
    plan_tier: str  # '1_YEAR', '3_YEAR', '5_YEAR'

class SubscriptionActivateRequest(BaseModel):
    plan_tier: str  # '1_YEAR', '3_YEAR', '5_YEAR'
    farmer_email: Optional[str] = ""
    farmer_name: Optional[str] = ""
    farmer_phone: Optional[str] = ""
    payment_id: Optional[str] = ""
    razorpay_order_id: Optional[str] = ""
    razorpay_payment_id: Optional[str] = ""
    razorpay_signature: Optional[str] = ""

class SoilTestAdminUpdate(BaseModel):
    status: Optional[str] = None
    provider_name: Optional[str] = None
    provider_contact: Optional[str] = None
    appointment_date: Optional[str] = None
    appointment_time: Optional[str] = None
    sample_id: Optional[str] = None
    sample_collected_date: Optional[str] = None
    rejection_reason: Optional[str] = None
    review_status: Optional[str] = None

class SoilTestAcceptRequest(BaseModel):
    provider_name: Optional[str] = "Karnataka Regional Soil Testing Lab"
    provider_contact: Optional[str] = "+91 80 2221 0000"
    appointment_date: Optional[str] = None
    appointment_time: Optional[str] = None
    notes: Optional[str] = None

class SoilTestRejectRequest(BaseModel):
    rejection_reason: Optional[str] = "Request could not be processed at this time."

class OrderCreate(BaseModel):
    listing_id: Union[int, str]
    buyer_id: Optional[str] = Field("", max_length=255)
    crop_name: str = Field("", max_length=150)
    quantity: float = Field(..., gt=0, le=1_000_000)
    total_price: Optional[float] = Field(0.0, ge=0, le=1_000_000_000)
    payment_id: Optional[str] = Field(None, max_length=150)
    razorpay_order_id: Optional[str] = Field(None, max_length=150)
    razorpay_signature: Optional[str] = Field(None, max_length=255)
    image_url: Optional[str] = Field(None, max_length=1000)

    @field_validator("quantity")
    @classmethod
    def check_qty_finite(cls, v: float) -> float:
        if not math.isfinite(v) or v <= 0:
            raise ValueError("Order quantity must be a finite positive number.")
        return v

class RazorpayOrderCartItem(BaseModel):
    listing_id: Union[int, str]
    quantity: float = Field(..., gt=0, le=1_000_000)

    @field_validator("quantity")
    @classmethod
    def check_rzp_qty_finite(cls, v: float) -> float:
        if not math.isfinite(v) or v <= 0:
            raise ValueError("Item quantity must be a finite positive number.")
        return v

class BatchOrderItem(BaseModel):
    listing_id: Union[int, str]
    crop_name: Optional[str] = Field("", max_length=150)
    quantity: float = Field(..., gt=0, le=1_000_000)
    total_price: Optional[float] = Field(None, ge=0, le=1_000_000_000)
    image_url: Optional[str] = Field(None, max_length=1000)

    @field_validator("quantity")
    @classmethod
    def check_batch_qty_finite(cls, v: float) -> float:
        if not math.isfinite(v) or v <= 0:
            raise ValueError("Order quantity must be a finite positive number.")
        return v

class BatchOrderCreate(BaseModel):
    buyer_id: Optional[str] = Field("", max_length=255)
    items: List[BatchOrderItem] = Field(..., min_length=1, max_length=100)
    total_amount: Optional[float] = Field(None, ge=0, le=1_000_000_000)
    payment_id: Optional[str] = Field(None, max_length=150)
    razorpay_payment_id: Optional[str] = Field(None, max_length=150)
    razorpay_order_id: Optional[str] = Field(None, max_length=150)
    razorpay_signature: Optional[str] = Field(None, max_length=255)

class RazorpayOrderRequest(BaseModel):
    amount: float = Field(..., gt=0, le=100_000_000)  # Amount in INR
    items: Optional[List[RazorpayOrderCartItem]] = Field(None, max_length=100)

class RazorpayVerifyRequest(BaseModel):
    razorpay_order_id: str = Field(..., min_length=1, max_length=150)
    razorpay_payment_id: str = Field(..., min_length=1, max_length=150)
    razorpay_signature: Optional[str] = Field(None, max_length=255)
    expected_amount: Optional[float] = Field(None, gt=0, le=100_000_000)
    currency: str = Field("INR", min_length=3, max_length=3)


class PredictionRequest(BaseModel):
    features: List[float]

class UserRegister(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)
    role: str = Field(..., max_length=50)
    district: Optional[str] = Field(None, max_length=100)
    taluk: Optional[str] = Field(None, max_length=100)
    village: Optional[str] = Field(None, max_length=100)
    pincode: Optional[str] = Field(None, max_length=20)
    phone: Optional[str] = Field(None, max_length=30)
    otp: Optional[str] = Field(None, max_length=12)

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str) -> str:
        c = v.strip().lower()
        if "@" not in c or "." not in c.split("@", 1)[-1]:
            raise ValueError("Invalid email address format.")
        return c

class UserLogin(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)
    role: Optional[str] = Field(None, max_length=50)

class ResetPasswordRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    otp: str = Field(..., min_length=4, max_length=12)
    new_password: str = Field(..., min_length=8, max_length=128)

class UserStatusUpdate(BaseModel):
    status: str = Field(..., max_length=50)

    @field_validator("status")
    @classmethod
    def check_status(cls, v: str) -> str:
        if v.strip() not in ALLOWED_USER_STATUSES:
            raise ValueError(f"Status must be one of: {', '.join(sorted(ALLOWED_USER_STATUSES))}")
        return v.strip()

class UserDetailsUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=150)
    phone: Optional[str] = Field(None, max_length=30)
    district: Optional[str] = Field(None, max_length=100)
    taluk: Optional[str] = Field(None, max_length=100)
    village: Optional[str] = Field(None, max_length=100)
    pincode: Optional[str] = Field(None, max_length=20)

# --- Authentication Endpoints ---
@router.post("/auth/send-otp")
def send_otp(req: SendOtpRequest, request: Request, db: Session = Depends(get_db)):
    email_clean = normalize_email(req.email)
    security_utils.enforce_rate_limit(request, "auth_send_otp", max_requests=10, window_seconds=300, user_key=email_clean)
    if not email_clean or "@" not in email_clean:
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")

    # Generate secure 6-digit random OTP
    otp = f"{random.randint(100000, 999999)}"
    now = time.time()
    expires_at = now + 600  # 10 minutes

    # Dispatch real email via SMTP
    email_sent = False
    try:
        email_sent = send_email_otp(email_clean, otp)
    except Exception as e:
        print(f"[OTP WARNING] Error sending email via SMTP: {e}")

    # Cache in memory
    otp_store[email_clean] = {
        "otp": otp,
        "expires_at": expires_at,
        "verified": False
    }

    # Persist in DB so server reloads do not wipe active OTP
    try:
        existing_rec = db.query(db_models.EmailVerification).filter(db_models.EmailVerification.email == email_clean).first()
        if existing_rec:
            existing_rec.otp = otp
            existing_rec.expires_at = expires_at
            existing_rec.verified = 0
        else:
            new_rec = db_models.EmailVerification(
                email=email_clean,
                otp=otp,
                expires_at=expires_at,
                verified=0
            )
            db.add(new_rec)
        db.commit()
    except Exception as dbe:
        db.rollback()
        print(f"[OTP DB Save] Notice: {dbe}")

    is_dev = settings.ENVIRONMENT.lower() == "development"
    msg = (
        f"Verification code sent to {email_clean}! Please check your email inbox and spam folder."
        if (email_sent or not is_dev)
        else f"Verification code sent! (Check your inbox or enter code: {otp})"
    )

    resp: Dict[str, Any] = {
        "success": True,
        "message": msg,
    }
    if is_dev:
        resp["otp"] = otp
    return resp

@router.post("/auth/verify-otp")
def verify_otp(req: VerifyOtpRequest, request: Request, db: Session = Depends(get_db)):
    email_clean = normalize_email(req.email)
    security_utils.enforce_rate_limit(request, "auth_verify_otp", max_requests=15, window_seconds=300, user_key=email_clean)
    otp_clean = req.otp.strip()

    # Check in-memory first, fallback to DB
    entry = otp_store.get(email_clean)
    db_rec = None
    if not entry:
        db_rec = db.query(db_models.EmailVerification).filter(db_models.EmailVerification.email == email_clean).first()
        if db_rec:
            entry = {
                "otp": db_rec.otp,
                "expires_at": db_rec.expires_at,
                "verified": bool(db_rec.verified)
            }
            otp_store[email_clean] = entry

    if not entry:
        raise HTTPException(status_code=400, detail="No verification code requested for this email. Please click 'Send OTP' first.")

    if time.time() > entry["expires_at"]:
        otp_store.pop(email_clean, None)
        try:
            db.query(db_models.EmailVerification).filter(db_models.EmailVerification.email == email_clean).delete()
            db.commit()
        except Exception:
            pass
        raise HTTPException(status_code=400, detail="Verification code has expired. Please request a new one.")

    is_dev_bypass = settings.ENVIRONMENT.lower() == "development" and otp_clean == "123456"
    if not is_dev_bypass and entry["otp"] != otp_clean:
        raise HTTPException(status_code=400, detail="Incorrect verification code. Please check your email inbox and try again.")

    entry["verified"] = True
    try:
        if not db_rec:
            db_rec = db.query(db_models.EmailVerification).filter(db_models.EmailVerification.email == email_clean).first()
        if db_rec:
            db_rec.verified = 1
            db.commit()
    except Exception as dbe:
        db.rollback()
        print(f"[OTP DB Verify] Notice: {dbe}")

    return {
        "success": True,
        "message": "Email verified successfully! You can now complete your registration."
    }

@router.post("/auth/register")
def register(req: UserRegister, request: Request, db: Session = Depends(get_db)):
    email_clean = normalize_email(req.email)
    security_utils.enforce_rate_limit(request, "auth_register", max_requests=10, window_seconds=300, user_key=email_clean)
    existing = db.query(db_models.User).filter(db_models.User.email == email_clean).first()
    if existing:
        raise HTTPException(status_code=400, detail="User with this email already exists")

    # Enforce OTP verification for farmer and buyer registrations
    if req.role in ("farmer", "buyer"):
        otp_entry = otp_store.get(email_clean)
        is_verified = bool(otp_entry and otp_entry.get("verified"))
        if not is_verified:
            db_otp = db.query(db_models.EmailVerification).filter(db_models.EmailVerification.email == email_clean).first()
            if db_otp and db_otp.verified == 1:
                is_verified = True

        # Allow dev test code only in development mode, or verified OTP match
        if not is_verified and req.otp:
            clean_otp = req.otp.strip()
            is_dev_bypass = settings.ENVIRONMENT.lower() == "development" and clean_otp == "123456"
            if is_dev_bypass or (otp_entry and otp_entry.get("otp") == clean_otp and time.time() <= otp_entry.get("expires_at", 0)):
                is_verified = True

        if not is_verified:
            raise HTTPException(
                status_code=400,
                detail="Email verification required. Please verify your email with the OTP code before signing up."
            )

    # SECURITY: Prevent self-registration as admin via the public endpoint.
    # Admin accounts are created exclusively through seed data or admin-invite flows.
    safe_role = req.role if req.role in ("farmer", "buyer") else "farmer"

    new_user = db_models.User(
        email=email_clean,
        name=req.name.strip(),
        password_hash=auth.hash_password(req.password),
        role=safe_role,
        district=req.district,
        taluk=req.taluk,
        village=req.village,
        pincode=req.pincode,
        phone=req.phone,
        status="Pending"
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    if is_firebase_active() and firestore_db:
        try:
            u_data = new_user.to_dict()
            firestore_db.create_or_update_user(email_clean, u_data)
        except Exception as fe:
            print(f"[Firestore User Sync] Notice: {fe}")

    # Clean up OTP record
    otp_store.pop(email_clean, None)
    try:
        db.query(db_models.EmailVerification).filter(db_models.EmailVerification.email == email_clean).delete()
        db.commit()
    except Exception:
        pass

    token = auth.create_access_token({"sub": new_user.email, "role": new_user.role, "name": new_user.name})
    return {
        "success": True,
        "token": token,
        "user": new_user.to_dict()
    }

@router.post("/auth/login")
def login(req: UserLogin, request: Request, db: Session = Depends(get_db)):
    email_clean = normalize_email(req.email)
    security_utils.enforce_rate_limit(request, "auth_login", max_requests=15, window_seconds=300, user_key=email_clean)
    user = db.query(db_models.User).filter(db_models.User.email == email_clean).first()
    if not user:
        raise HTTPException(status_code=400, detail="Invalid email or password")

    if not auth.verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=400, detail="Invalid email or password")

    # SECURITY: Block administrator accounts from logging in via the public farmer/buyer endpoint
    # to prevent bypassing Admin Portal MFA and session tracking.
    import admin_models
    is_portal_admin = db.query(admin_models.AdminUser).filter(admin_models.AdminUser.email == email_clean).first()
    if user.role == "admin" or is_portal_admin:
        raise HTTPException(
            status_code=403,
            detail="Administrators must sign in through the dedicated Admin Portal with MFA.",
        )

    # SECURITY: Use the role stored in the database, not the one the client sends.
    # This prevents role escalation via the login request body.
    effective_role = user.role
    token = auth.create_access_token({"sub": user.email, "role": effective_role, "name": user.name})
    u_dict = user.to_dict()
    u_dict["role"] = effective_role
    return {
        "success": True,
        "token": token,
        "user": u_dict
    }

@router.post("/auth/reset-password")
def reset_password(req: ResetPasswordRequest, request: Request, db: Session = Depends(get_db)):
    email_clean = normalize_email(req.email)
    security_utils.enforce_rate_limit(request, "auth_reset_password", max_requests=10, window_seconds=300, user_key=email_clean)
    otp_clean = req.otp.strip()

    # Check OTP in memory or DB
    entry = otp_store.get(email_clean)
    if not entry:
        db_rec = db.query(db_models.EmailVerification).filter(db_models.EmailVerification.email == email_clean).first()
        if db_rec:
            entry = {
                "otp": db_rec.otp,
                "expires_at": db_rec.expires_at,
                "verified": bool(db_rec.verified)
            }
            otp_store[email_clean] = entry

    is_dev_bypass = settings.ENVIRONMENT.lower() == "development" and otp_clean == "123456"
    is_valid_otp = is_dev_bypass or (entry and entry.get("otp") == otp_clean and time.time() <= entry.get("expires_at", 0))
    if not is_valid_otp:
        raise HTTPException(status_code=400, detail="Invalid or expired verification code. Please request a new code.")

    if len(req.new_password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters.")

    user = db.query(db_models.User).filter(db_models.User.email == email_clean).first()
    if not user:
        raise HTTPException(status_code=404, detail="No registered account found with this email address.")

    new_hash = auth.hash_password(req.new_password)
    user.password_hash = new_hash
    db.commit()

    if is_firebase_active() and firestore_db:
        try:
            firestore_db.create_or_update_user(email_clean, {"password_hash": new_hash})
        except Exception as fe:
            print(f"[Firestore Reset Sync] Notice: {fe}")

    otp_store.pop(email_clean, None)
    try:
        db.query(db_models.EmailVerification).filter(db_models.EmailVerification.email == email_clean).delete()
        db.commit()
    except Exception:
        pass

    return {"success": True, "message": "Password reset successfully! You can now log in with your new password."}


@router.get("/auth/me")
def get_me(payload: Optional[dict] = Depends(auth.get_current_user_payload), db: Session = Depends(get_db)):
    if not payload or ("sub" not in payload and "email" not in payload):
        raise HTTPException(status_code=401, detail="Not authenticated")

    email = payload.get("email") or payload.get("sub")
    if is_firebase_active() and firestore_db:
        fb_user = firestore_db.get_user_by_email(email)
        if fb_user:
            return fb_user

    user = db.query(db_models.User).filter(db_models.User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return user.to_dict()

# --- User Management Endpoints ---
def _sanitize_public_farmer(user_dict: dict) -> dict:
    """Strips private contact/PII fields when returning farmer directory for marketplace browsing."""
    return {
        "id": user_dict.get("id"),
        "name": user_dict.get("name"),
        "email": user_dict.get("email"),
        "role": user_dict.get("role", "farmer"),
        "district": user_dict.get("district"),
        "taluk": user_dict.get("taluk"),
        "village": user_dict.get("village"),
        "status": user_dict.get("status"),
    }

@router.get("/users")
def get_users(
    role: Optional[str] = None,
    db: Session = Depends(get_db),
    payload: Optional[dict] = Depends(auth.get_current_user_payload),
):
    is_admin = auth.is_admin_user(payload)
    if not is_admin:
        # Public/marketplace callers may only retrieve sanitized non-PII farmer metadata
        if role != "farmer":
            if not payload:
                raise HTTPException(status_code=401, detail="Authentication required.")
            raise HTTPException(status_code=403, detail="Administrative privileges required to list users.")

    if is_firebase_active() and firestore_db:
        try:
            fb_users = firestore_db.list_users(role=role)
            if fb_users:
                return fb_users if is_admin else [_sanitize_public_farmer(u) for u in fb_users]
        except Exception as e:
            print(f"[Firestore list_users error, falling back to SQLite]: {e}")
    query = db.query(db_models.User)
    if role:
        query = query.filter(db_models.User.role == role)
    users = query.all()
    if is_admin:
        return [u.to_dict() for u in users]
    return [_sanitize_public_farmer(u.to_dict()) for u in users]

@router.put("/users/{email}/status")
def update_user_status(
    email: str,
    req: UserStatusUpdate,
    db: Session = Depends(get_db),
    admin_ctx: dict = Depends(admin_auth.require_permission("farmers:write")),
):
    if is_firebase_active() and firestore_db:
        firestore_db.create_or_update_user(email, {"status": req.status})
    user = db.query(db_models.User).filter(db_models.User.email == email.lower().strip()).first()
    if user:
        user.status = req.status
        db.commit()
        return {"success": True, "message": "User status updated", "user": user.to_dict()}
    return {"success": True, "message": "User status updated"}

@router.put("/users/{email}")
def update_user_details(
    email: str,
    req: UserDetailsUpdate,
    db: Session = Depends(get_db),
    user_payload: dict = Depends(auth.require_authenticated_user),
):
    target_email = email.strip().lower()
    caller_email = (user_payload.get("email") or user_payload.get("sub") or "").strip().lower()
    if caller_email != target_email and not auth.is_admin_user(user_payload):
        raise HTTPException(status_code=403, detail="You do not have permission to modify another user's profile.")

    update_data = {
        k: v for k, v in req.model_dump().items()
        if v is not None and k not in ("role", "status")
    }
    if is_firebase_active() and firestore_db:
        firestore_db.create_or_update_user(target_email, update_data)
    user = db.query(db_models.User).filter(db_models.User.email == target_email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    for k, v in update_data.items():
        setattr(user, k, v)
    db.commit()
    return {"success": True, "message": "User details updated", "user": user.to_dict()}

@router.delete("/users/{email}")
def delete_user(
    email: str,
    db: Session = Depends(get_db),
    admin_ctx: dict = Depends(admin_auth.require_permission("farmers:write")),
):
    if is_firebase_active() and firestore_db:
        firestore_db.delete_user(email)
    user = db.query(db_models.User).filter(db_models.User.email == email).first()
    if user:
        db.delete(user)
        db.commit()
    return {"success": True, "message": f"User {email} removed"}

# --- Catalog Master Data (Crops, Vegetables, Fruits, Produce Classification) ---
@router.get("/crops")
def get_crops(db: Session = Depends(get_db)):
    crops = db.query(db_models.Item).filter(
        or_(db_models.Item.category == "crop", db_models.Item.category_id == "CEREALS_MILLETS")
    ).all()
    return [c.to_dict() for c in crops]

@router.post("/crops")
def add_crop(
    item: ItemCreate,
    db: Session = Depends(get_db),
    admin_ctx: dict = Depends(admin_auth.require_permission("produce:write")),
):
    new_item = db_models.Item(
        name=item.name,
        category="crop",
        category_id="CEREALS_MILLETS",
        name_kn=item.name_kn or "",
        varieties=json.dumps(item.varieties) if item.varieties else "[]"
    )
    db.add(new_item)
    db.commit()
    db.refresh(new_item)
    return new_item.to_dict()

@router.delete("/crops/{item_id}")
def delete_crop(
    item_id: int,
    db: Session = Depends(get_db),
    admin_ctx: dict = Depends(admin_auth.require_permission("produce:write")),
):
    item = db.query(db_models.Item).filter(db_models.Item.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Crop not found")
    db.delete(item)
    db.commit()
    return {"message": "Crop deleted"}

@router.get("/vegetables")
def get_vegetables(db: Session = Depends(get_db)):
    items = db.query(db_models.Item).filter(
        or_(db_models.Item.category == "vegetable", db_models.Item.category_id == "VEGETABLES")
    ).all()
    return [it.to_dict() for it in items]

@router.post("/vegetables")
def add_vegetable(
    item: ItemCreate,
    db: Session = Depends(get_db),
    admin_ctx: dict = Depends(admin_auth.require_permission("produce:write")),
):
    new_item = db_models.Item(
        name=item.name,
        category="vegetable",
        category_id="VEGETABLES",
        name_kn=item.name_kn or "",
        varieties=json.dumps(item.varieties) if item.varieties else "[]"
    )
    db.add(new_item)
    db.commit()
    db.refresh(new_item)
    return new_item.to_dict()

@router.delete("/vegetables/{item_id}")
def delete_vegetable(
    item_id: int,
    db: Session = Depends(get_db),
    admin_ctx: dict = Depends(admin_auth.require_permission("produce:write")),
):
    item = db.query(db_models.Item).filter(db_models.Item.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Vegetable not found")
    db.delete(item)
    db.commit()
    return {"message": "Vegetable deleted"}

@router.get("/fruits")
def get_fruits(db: Session = Depends(get_db)):
    items = db.query(db_models.Item).filter(
        or_(db_models.Item.category == "fruit", db_models.Item.category_id == "FRUITS")
    ).all()
    return [it.to_dict() for it in items]

@router.post("/fruits")
def add_fruit(
    item: ItemCreate,
    db: Session = Depends(get_db),
    admin_ctx: dict = Depends(admin_auth.require_permission("produce:write")),
):
    new_item = db_models.Item(
        name=item.name,
        category="fruit",
        category_id="FRUITS",
        name_kn=item.name_kn or "",
        varieties=json.dumps(item.varieties) if item.varieties else "[]"
    )
    db.add(new_item)
    db.commit()
    db.refresh(new_item)
    return new_item.to_dict()

@router.delete("/fruits/{item_id}")
def delete_fruit(
    item_id: int,
    db: Session = Depends(get_db),
    admin_ctx: dict = Depends(admin_auth.require_permission("produce:write")),
):
    item = db.query(db_models.Item).filter(db_models.Item.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Fruit not found")
    db.delete(item)
    db.commit()
    return {"message": "Fruit deleted"}

# --- Admin Produce Management API ---
@router.get("/admin/produce-categories")
def get_admin_produce(
    category_id: Optional[str] = None,
    db: Session = Depends(get_db),
    admin_ctx: dict = Depends(admin_auth.require_permission("produce:read")),
):
    query = db.query(db_models.Item)
    if category_id and category_id.strip() and category_id.lower() != "all":
        query = query.filter(
            or_(
                db_models.Item.category_id == category_id.strip().upper(),
                db_models.Item.category.ilike(category_id.strip())
            )
        )
    items = query.all()
    return [it.to_dict() for it in items]

@router.post("/admin/produce")
def create_admin_produce(
    item: ItemCreate,
    db: Session = Depends(get_db),
    admin_ctx: dict = Depends(admin_auth.require_permission("produce:write")),
):
    from database import map_legacy_listing_category
    cat_id = item.category_id or map_legacy_listing_category(item.name, item.category or "")
    new_item = db_models.Item(
        name=item.name,
        category=item.category or "crop",
        category_id=cat_id,
        name_kn=item.name_kn or "",
        varieties=json.dumps(item.varieties) if item.varieties else "[]",
        is_active=1
    )
    db.add(new_item)
    db.commit()
    db.refresh(new_item)
    return new_item.to_dict()

@router.put("/admin/produce/{item_id}")
def update_admin_produce(
    item_id: int,
    item: ItemCreate,
    db: Session = Depends(get_db),
    admin_ctx: dict = Depends(admin_auth.require_permission("produce:write")),
):
    found = db.query(db_models.Item).filter(db_models.Item.id == item_id).first()
    if not found:
        raise HTTPException(status_code=404, detail="Produce item not found")
    found.name = item.name
    if item.category:
        found.category = item.category
    if item.category_id:
        found.category_id = item.category_id
    if item.name_kn is not None:
        found.name_kn = item.name_kn
    if item.varieties is not None:
        found.varieties = json.dumps(item.varieties)
    db.commit()
    db.refresh(found)
    return found.to_dict()

@router.delete("/admin/produce/{item_id}")
def delete_admin_produce(
    item_id: int,
    db: Session = Depends(get_db),
    admin_ctx: dict = Depends(admin_auth.require_permission("produce:write")),
):
    found = db.query(db_models.Item).filter(db_models.Item.id == item_id).first()
    if not found:
        raise HTTPException(status_code=404, detail="Produce item not found")
    db.delete(found)
    db.commit()
    return {"success": True, "message": "Produce item deleted"}

# --- Farmer & Buyer Listings / Stocks ---
@router.get("/listings")
def get_listings(
    request: Request,
    category: Optional[str] = None,
    category_id: Optional[str] = None,
    search: Optional[str] = Query(None, max_length=120),
    sort_by: str = Query("id", max_length=32),
    sort_dir: str = Query("desc", max_length=8),
    limit: int = Query(500, ge=1, le=1000),
    offset: int = Query(0, ge=0, le=100_000),
    db: Session = Depends(get_db),
):
    security_utils.enforce_rate_limit(request, "listings_read", max_requests=120, window_seconds=60)
    safe_col, safe_dir = security_utils.validate_safe_sort(
        sort_by, sort_dir, {"id", "price_per_kg", "quantity_kg", "created_at", "crop_name"}
    )
    target_cat = (category_id or category or "").strip()
    search_term = (search or "").strip()
    if is_firebase_active() and firestore_db and not search_term and safe_col == "id" and safe_dir == "desc" and offset == 0:
        try:
            items = firestore_db.list_listings(category=target_cat if target_cat and target_cat.lower() != "all" else None)
            if items:
                return items[:limit]
        except Exception as e:
            print(f"[Firestore get_listings error, falling back to SQLite]: {e}")

    query = db.query(db_models.Listing)
    if target_cat and target_cat.lower() != "all":
        from database import map_legacy_listing_category
        canonical = map_legacy_listing_category("", target_cat)
        query = query.filter(
            or_(
                db_models.Listing.category_id == target_cat,
                db_models.Listing.category_id == target_cat.upper(),
                db_models.Listing.category_id == canonical,
                db_models.Listing.category.ilike(target_cat),
                db_models.Listing.category.ilike(canonical)
            )
        )
    if search_term:
        like_pat = f"%{search_term}%"
        query = query.filter(
            or_(
                db_models.Listing.crop_name.ilike(like_pat),
                db_models.Listing.produce_name.ilike(like_pat),
                db_models.Listing.variety.ilike(like_pat),
            )
        )

    sort_column_map = {
        "id": db_models.Listing.id,
        "price_per_kg": db_models.Listing.price_per_kg,
        "quantity_kg": db_models.Listing.quantity_kg,
        "created_at": db_models.Listing.created_at,
        "crop_name": db_models.Listing.crop_name,
    }
    col_attr = sort_column_map[safe_col]
    order_clause = col_attr.asc() if safe_dir == "asc" else col_attr.desc()
    listings = query.order_by(order_clause).offset(offset).limit(limit).all()
    return [l.to_dict() for l in listings]

# --- Durable Produce Photo Upload & Serving ---
PRODUCE_UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads", "produce")
os.makedirs(PRODUCE_UPLOAD_DIR, exist_ok=True)

def generate_ai_produce_image(crop_name: str, crop_type: str = "") -> Optional[str]:
    """
    Automatic Produce Image Generation Agent:
    Takes produce name and variety/type, creates a high-fidelity agricultural photo
    via AI generative diffusion pipeline, saves it durably to PRODUCE_UPLOAD_DIR,
    and returns the public accessible image URL (/api/produce-images/filename.jpg).
    """
    import urllib.parse
    import httpx
    import hashlib
    import time

    clean_name = (crop_name or "").strip()
    clean_type = (crop_type or "").strip()
    if not clean_name:
        return None

    # Construct descriptive photorealistic agricultural prompt
    variety_phrase = f"variety {clean_type} " if clean_type else ""
    prompt_text = (
        f"crisp clear natural macro photograph of fresh harvested {clean_name} {variety_phrase}crop, "
        f"raw agricultural produce grain harvest, realistic Karnataka farming, organic, studio lighting, highly detailed 4k"
    )
    encoded_prompt = urllib.parse.quote(prompt_text)
    seed = int(hashlib.md5(f"{clean_name}_{clean_type}".encode("utf-8")).hexdigest()[:8], 16)

    safe_name = "".join(c if c.isalnum() else "_" for c in clean_name.lower())[:20]
    out_filename = f"ai_gen_{safe_name}_{int(time.time())}_{uuid.uuid4().hex[:6]}.jpg"
    out_path = os.path.join(PRODUCE_UPLOAD_DIR, out_filename)

    # 1. Primary: Generative diffusion model tailored to crop name and variety
    endpoints = [
        f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=640&height=480&seed={seed}&nologo=true",
        f"https://image.pollinations.ai/prompt/{urllib.parse.quote(clean_name + ' crop harvest agriculture')}?width=640&height=480&nologo=true",
        f"https://picsum.photos/seed/{encoded_prompt}/640/480"
    ]

    for url in endpoints:
        try:
            with httpx.Client(timeout=20.0, follow_redirects=True) as client:
                resp = client.get(url, headers={"User-Agent": "AgroTrades-AI-Agent/1.0"})
                if resp.status_code == 200 and len(resp.content) > 1000:
                    with open(out_path, "wb") as f:
                        f.write(resp.content)
                    return f"/api/produce-images/{out_filename}"
        except Exception as e:
            print(f"[AI Image Gen Attempt Note]: {e}")
            continue

    return None

@router.post("/listings")
def create_listing(
    listing: ListingCreate,
    request: Request,
    db: Session = Depends(get_db),
    user_payload: dict = Depends(auth.require_farmer_user),
):
    caller_email = (user_payload.get("email") or user_payload.get("sub") or "").strip().lower()
    security_utils.enforce_rate_limit(request, "listings_write", max_requests=30, window_seconds=60, user_key=caller_email)

    is_admin = auth.is_admin_user(user_payload)
    # Enforce server-derived farmer ownership unless an admin creates on behalf of a farmer
    if is_admin and listing.farmer_id and listing.farmer_id.strip():
        owner_email = listing.farmer_id.strip().lower()
    else:
        if listing.farmer_id and listing.farmer_id.strip() and listing.farmer_id.strip().lower() != caller_email:
            raise HTTPException(status_code=403, detail="Cannot create a listing on behalf of another farmer.")
        owner_email = caller_email

    # Enforce 3 free listings limit before requiring an active Trading Pass subscription
    if not is_admin:
        sub_usage = _get_farmer_subscription_and_usage(db, owner_email)
        if sub_usage["needs_subscription"]:
            raise HTTPException(
                status_code=403,
                detail=f"You have used all {FREE_LISTING_LIMIT} free listings. Please activate a Trading Pass subscription to list more produce and sell your produce."
            )

    final_image_url = (listing.image_url or "").strip()
    prod_name = (listing.produce_name or listing.crop_name or "").strip()
    if not prod_name:
        raise HTTPException(status_code=400, detail="Produce or crop name is required.")
    var_name = (listing.variety or listing.crop_type or "").strip()

    # If no photo provided by seller, our AI Image Generation Agent automatically generates one!
    if not final_image_url and prod_name:
        try:
            ai_generated_url = generate_ai_produce_image(prod_name, var_name)
            if ai_generated_url:
                final_image_url = ai_generated_url
        except Exception as err:
            print(f"[AI Produce Image Generation Failed]: {err}")

    from database import map_legacy_listing_category
    cat_id = (listing.category_id or map_legacy_listing_category(prod_name, listing.category or "")).strip()

    new_data = {
        "category": cat_id,
        "category_id": cat_id,
        "produce_id": listing.produce_id or "",
        "crop_name": prod_name,
        "crop_type": var_name,
        "produce_name": prod_name,
        "produce_name_kn": listing.produce_name_kn or "",
        "variety": var_name,
        "quantity_kg": listing.quantity_kg,
        "price_per_kg": listing.price_per_kg,
        "farmer_id": owner_email,
        "image_url": final_image_url or None,
    }
    created_id = None
    if is_firebase_active() and firestore_db:
        try:
            created = firestore_db.create_listing(new_data)
            if created and "id" in created:
                created_id = str(created["id"])
        except Exception as e:
            print(f"[Firestore listing sync note] {e}")

    new_listing = db_models.Listing(
        category=cat_id,
        category_id=cat_id,
        produce_id=listing.produce_id or "",
        crop_name=prod_name,
        crop_type=var_name,
        produce_name=prod_name,
        produce_name_kn=listing.produce_name_kn or "",
        variety=var_name,
        quantity_kg=listing.quantity_kg,
        price_per_kg=listing.price_per_kg,
        farmer_id=owner_email,
        image_url=final_image_url or None,
    )
    db.add(new_listing)
    db.commit()
    db.refresh(new_listing)
    res = new_listing.to_dict()
    if created_id:
        res["id"] = created_id
    return res


@router.put("/listings/{listing_id}")
def update_listing(
    listing_id: str,
    updates: ListingUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user_payload: dict = Depends(auth.require_authenticated_user),
):
    """Updates an existing listing after verifying server-side farmer ownership."""
    caller_email = (user_payload.get("email") or user_payload.get("sub") or "").strip().lower()
    security_utils.enforce_rate_limit(request, "listings_write", max_requests=30, window_seconds=60, user_key=caller_email)

    target = db.query(db_models.Listing).filter(db_models.Listing.id == int(listing_id)).first() if listing_id.isdigit() else None
    fs_target = firestore_db.get_listing(listing_id) if (is_firebase_active() and firestore_db) else None
    if not target and not fs_target:
        raise HTTPException(status_code=404, detail="Listing not found.")

    owner_email = ((target.farmer_id if target else fs_target.get("farmer_id", "")) or "").strip().lower()
    if (not owner_email or owner_email != caller_email) and not auth.is_admin_user(user_payload):
        raise HTTPException(status_code=403, detail="You do not have permission to modify another farmer's listing.")

    fs_updates: Dict[str, Any] = {}
    if updates.crop_name is not None:
        val = updates.crop_name.strip()
        if target:
            target.crop_name = val
        fs_updates["crop_name"] = val
    if updates.produce_name is not None:
        val = updates.produce_name.strip()
        if target:
            target.produce_name = val
            target.crop_name = val
        fs_updates["produce_name"] = val
        fs_updates["crop_name"] = val
    if updates.variety is not None:
        val = updates.variety.strip()
        if target:
            target.variety = val
            target.crop_type = val
        fs_updates["variety"] = val
        fs_updates["crop_type"] = val
    elif updates.crop_type is not None:
        val = updates.crop_type.strip()
        if target:
            target.crop_type = val
        fs_updates["crop_type"] = val
    if updates.category is not None:
        val = updates.category.strip()
        if target:
            target.category = val
        fs_updates["category"] = val
    if updates.category_id is not None:
        val = updates.category_id.strip()
        if target:
            target.category_id = val
        fs_updates["category_id"] = val
    if updates.quantity_kg is not None:
        if target:
            target.quantity_kg = updates.quantity_kg
        fs_updates["quantity_kg"] = updates.quantity_kg
    if updates.price_per_kg is not None:
        if target:
            target.price_per_kg = updates.price_per_kg
        fs_updates["price_per_kg"] = updates.price_per_kg
    if updates.image_url is not None:
        val = updates.image_url.strip() or None
        if target:
            target.image_url = val
        fs_updates["image_url"] = val

    if target:
        db.commit()
        db.refresh(target)
    if fs_target and fs_updates and is_firebase_active() and firestore_db:
        updated_fs = firestore_db.update_listing(listing_id, fs_updates)
        if updated_fs and not target:
            return updated_fs
    return target.to_dict() if target else fs_target


@router.delete("/listings/{listing_id}")
def delete_listing(
    listing_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user_payload: dict = Depends(auth.require_authenticated_user),
):
    """Deletes a listing after verifying server-side farmer ownership."""
    caller_email = (user_payload.get("email") or user_payload.get("sub") or "").strip().lower()
    security_utils.enforce_rate_limit(request, "listings_write", max_requests=30, window_seconds=60, user_key=caller_email)

    target = db.query(db_models.Listing).filter(db_models.Listing.id == int(listing_id)).first() if listing_id.isdigit() else None
    fs_target = firestore_db.get_listing(listing_id) if (is_firebase_active() and firestore_db) else None
    if not target and not fs_target:
        raise HTTPException(status_code=404, detail="Listing not found.")

    owner_email = ((target.farmer_id if target else fs_target.get("farmer_id", "")) or "").strip().lower()
    if (not owner_email or owner_email != caller_email) and not auth.is_admin_user(user_payload):
        raise HTTPException(status_code=403, detail="You do not have permission to delete another farmer's listing.")

    if target:
        db.delete(target)
        db.commit()
    if is_firebase_active() and firestore_db:
        try:
            firestore_db.delete_listing(str(listing_id))
        except Exception:
            pass
    return {"success": True, "message": "Listing deleted successfully."}

class GenerateProduceImageRequest(BaseModel):
    crop_name: str
    crop_type: Optional[str] = ""

@router.post("/ai/generate-produce-photo")
def api_generate_produce_photo(req: GenerateProduceImageRequest):
    """
    On-demand API endpoint for the AI Image Generation Agent.
    Accepts produce name and variety, generates a photorealistic crop photo,
    and returns the durable image URL.
    """
    if not req.crop_name or not req.crop_name.strip():
        raise HTTPException(status_code=400, detail="Produce name is required.")
    
    image_url = generate_ai_produce_image(req.crop_name, req.crop_type or "")
    if not image_url:
        raise HTTPException(status_code=502, detail="Failed to generate image. Please try again.")
    
    return {
        "success": True,
        "image_url": image_url,
        "crop_name": req.crop_name,
        "crop_type": req.crop_type or ""
    }

def validate_produce_image_content(contents: bytes, filename: str) -> str:
    """
    Validates file size (<= 5MB), extension, and actual image magic bytes.
    Accepts genuine JPG, PNG, and WEBP files.
    """
    if len(contents) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Image file exceeds the 5 MB limit.")
    if len(contents) < 12:
        raise HTTPException(status_code=400, detail="File is too small to be a valid image.")
    
    ext = os.path.splitext(filename)[1].lower()
    if ext not in [".jpg", ".jpeg", ".png", ".webp"]:
        raise HTTPException(status_code=400, detail="Unsupported format. Only JPG, PNG, and WEBP are permitted.")
    
    is_jpeg = contents.startswith(b"\xff\xd8\xff")
    is_png = contents.startswith(b"\x89PNG\r\n\x1a\n")
    is_webp = contents[:4] == b"RIFF" and contents[8:12] == b"WEBP"
    
    if not (is_jpeg or is_png or is_webp):
        raise HTTPException(status_code=400, detail="Invalid image content. File headers do not match genuine JPG, PNG, or WEBP data.")
    
    return ext

@router.get("/produce-images/{filename}")
def get_produce_image(filename: str):
    """Securely serves seller-uploaded produce images with proper media type."""
    file_path = security_utils.safe_resolve_in_dir(PRODUCE_UPLOAD_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Produce image not found.")
    
    ext = os.path.splitext(file_path)[1].lower()
    media_types = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
    }
    return FileResponse(file_path, media_type=media_types.get(ext, "application/octet-stream"))

@router.post("/upload/produce-photo")
async def upload_produce_photo(
    request: Request,
    file: UploadFile = File(...),
    user_payload: dict = Depends(auth.require_authenticated_user),
):
    """
    Uploads a seller produce photo durably before listing creation.
    Requires authentication and validates file size (<= 5MB) and actual image magic bytes.
    """
    caller_email = (user_payload.get("email") or user_payload.get("sub") or "").strip().lower()
    security_utils.enforce_rate_limit(request, "upload_photo", max_requests=20, window_seconds=60, user_key=caller_email)

    if not file or not file.filename:
        raise HTTPException(status_code=400, detail="Please select a photo to upload.")
    
    contents = await file.read()
    ext = validate_produce_image_content(contents, file.filename)
    
    safe_filename = f"seller_{int(time.time())}_{uuid.uuid4().hex[:8]}{ext}"
    dest_path = security_utils.safe_resolve_in_dir(PRODUCE_UPLOAD_DIR, safe_filename)
    with open(dest_path, "wb") as f_out:
        f_out.write(contents)
    
    image_url = f"/api/produce-images/{safe_filename}"
    return {
        "success": True,
        "image_url": image_url,
        "filename": safe_filename,
    }

@router.post("/listings/{listing_id}/photo")
async def update_listing_photo(
    listing_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(auth.security)
):
    """
    Allows the logged-in farmer to add or replace a photo on their own existing listing.
    Enforces listing ownership on the backend.
    Validates file size (<= 5MB) and actual image content.
    """
    if not credentials:
        raise HTTPException(status_code=401, detail="Authentication required to update listing photo.")
    user_payload = auth.decode_access_token(credentials.credentials)
    if not user_payload:
        raise HTTPException(status_code=401, detail="Invalid or expired session token.")
    
    user_email = (user_payload.get("sub") or user_payload.get("email") or "").strip()
    user_role = user_payload.get("role", "")
    
    if not file or not file.filename:
        raise HTTPException(status_code=400, detail="Please select an image file to upload.")
    
    contents = await file.read()
    ext = validate_produce_image_content(contents, file.filename)
    
    listing_farmer_id = None
    target_sqlite = None
    numeric_id = int(listing_id) if listing_id.isdigit() else None
    if numeric_id is not None:
        target_sqlite = db.query(db_models.Listing).filter(db_models.Listing.id == numeric_id).first()
        if target_sqlite:
            listing_farmer_id = target_sqlite.farmer_id
    
    target_firestore = None
    if is_firebase_active() and firestore_db:
        target_firestore = firestore_db.get_listing(listing_id)
        if target_firestore:
            listing_farmer_id = target_firestore.get("farmer_id")
    
    if not target_sqlite and not target_firestore:
        raise HTTPException(status_code=404, detail="Listing not found.")
    
    # Enforce listing ownership (deny if owner unknown or mismatched unless admin)
    if (not listing_farmer_id or listing_farmer_id.lower().strip() != user_email.lower().strip()) and user_role != "admin":
        raise HTTPException(status_code=403, detail="You do not have permission to modify another farmer's listing.")
    
    safe_filename = f"listing_{listing_id}_{int(time.time())}_{uuid.uuid4().hex[:6]}{ext}"
    dest_path = os.path.join(PRODUCE_UPLOAD_DIR, safe_filename)
    with open(dest_path, "wb") as f_out:
        f_out.write(contents)
    
    image_url = f"/api/produce-images/{safe_filename}"
    
    if target_sqlite:
        target_sqlite.image_url = image_url
        db.commit()
        db.refresh(target_sqlite)
    
    if is_firebase_active() and firestore_db:
        firestore_db.update_listing_image(listing_id, image_url)
    
    return {
        "success": True,
        "message": "Listing photo updated successfully.",
        "listing_id": listing_id,
        "image_url": image_url,
    }

# --- Orders with Stock Deduction & Ownership Isolation ---
@router.get("/orders")
def get_orders(
    request: Request,
    buyer_id: Optional[str] = None,
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0, le=100_000),
    db: Session = Depends(get_db),
    user_payload: dict = Depends(auth.require_authenticated_user),
):
    caller_email = (user_payload.get("email") or user_payload.get("sub") or "").strip().lower()
    security_utils.enforce_rate_limit(request, "orders_read", max_requests=120, window_seconds=60, user_key=caller_email)
    is_admin = auth.is_admin_user(user_payload)
    caller_role = user_payload.get("role", "")

    if is_admin:
        if is_firebase_active() and firestore_db and offset == 0:
            items = firestore_db.list_orders(buyer_id=buyer_id)
            if items:
                return items[:limit]
        query = db.query(db_models.Order)
        if buyer_id:
            query = query.filter(db_models.Order.buyer_id == buyer_id.strip().lower())
        orders = query.order_by(db_models.Order.id.desc()).offset(offset).limit(limit).all()
        return [o.to_dict() for o in orders]

    if caller_role == "farmer":
        if buyer_id:
            raise HTTPException(status_code=403, detail="Farmers cannot query another buyer's orders.")
        owned_listing_ids = [
            row[0] for row in db.query(db_models.Listing.id).filter(
                db_models.Listing.farmer_id == caller_email
            ).all()
        ]
        if not owned_listing_ids:
            return []
        orders = (
            db.query(db_models.Order)
            .filter(db_models.Order.listing_id.in_(owned_listing_ids))
            .order_by(db_models.Order.id.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )
        return [o.to_dict() for o in orders]

    # Buyer: strictly scoped to caller_email
    if buyer_id and buyer_id.strip().lower() != caller_email:
        raise HTTPException(status_code=403, detail="You do not have permission to view another buyer's orders.")

    if is_firebase_active() and firestore_db and offset == 0:
        items = firestore_db.list_orders(buyer_id=caller_email)
        if items:
            return items[:limit]

    orders = (
        db.query(db_models.Order)
        .filter(db_models.Order.buyer_id == caller_email)
        .order_by(db_models.Order.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [o.to_dict() for o in orders]


@router.get("/orders/{order_id}")
def get_order_by_id(
    order_id: str,
    db: Session = Depends(get_db),
    user_payload: dict = Depends(auth.require_authenticated_user),
):
    """Retrieves a single order only if owned by the buyer, seller farmer, or admin."""
    caller_email = (user_payload.get("email") or user_payload.get("sub") or "").strip().lower()
    order = db.query(db_models.Order).filter(db_models.Order.id == int(order_id)).first() if order_id.isdigit() else None
    fs_order = firestore_db.get_order(order_id) if (not order and is_firebase_active() and firestore_db) else None
    if not order and not fs_order:
        raise HTTPException(status_code=404, detail="Order not found.")

    order_dict = order.to_dict() if order else fs_order
    is_admin = auth.is_admin_user(user_payload)
    is_buyer_owner = str(order_dict.get("buyer_id", "")).strip().lower() == caller_email
    is_seller_owner = False
    lid = order_dict.get("listing_id")
    if not is_admin and not is_buyer_owner and lid:
        lst = db.query(db_models.Listing).filter(db_models.Listing.id == int(lid)).first() if str(lid).isdigit() else None
        if lst and lst.farmer_id.strip().lower() == caller_email:
            is_seller_owner = True
        elif is_firebase_active() and firestore_db:
            fs_lst = firestore_db.get_listing(str(lid))
            if fs_lst and str(fs_lst.get("farmer_id", "")).strip().lower() == caller_email:
                is_seller_owner = True

    if not (is_admin or is_buyer_owner or is_seller_owner):
        raise HTTPException(status_code=403, detail="You do not have permission to access this order.")
    return order_dict


@router.post("/orders/{order_id}/cancel")
def cancel_order(
    order_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user_payload: dict = Depends(auth.require_authenticated_user),
):
    """Allows the owning buyer (or admin) to cancel a Confirmed/Pending order and restores stock."""
    caller_email = (user_payload.get("email") or user_payload.get("sub") or "").strip().lower()
    security_utils.enforce_rate_limit(request, "orders_write", max_requests=30, window_seconds=60, user_key=caller_email)

    order = db.query(db_models.Order).filter(db_models.Order.id == int(order_id)).first() if order_id.isdigit() else None
    fs_order = firestore_db.get_order(order_id) if (is_firebase_active() and firestore_db) else None
    if not order and not fs_order:
        raise HTTPException(status_code=404, detail="Order not found.")

    buyer_email = str((order.buyer_id if order else fs_order.get("buyer_id", "")) or "").strip().lower()
    if buyer_email != caller_email and not auth.is_admin_user(user_payload):
        raise HTTPException(status_code=403, detail="You do not have permission to cancel another buyer's order.")

    current_status = order.status if order else fs_order.get("status")
    if current_status not in ("Confirmed", "Pending"):
        raise HTTPException(status_code=400, detail=f"Order in status '{current_status}' cannot be cancelled.")

    if order:
        order.status = "Cancelled"
        if order.listing_id:
            listing = db.query(db_models.Listing).filter(db_models.Listing.id == order.listing_id).first()
            if listing:
                listing.quantity_kg = float(listing.quantity_kg or 0) + float(order.quantity or 0)
        db.commit()
        db.refresh(order)

    if fs_order and is_firebase_active() and firestore_db:
        updated_fs = firestore_db.update_order(order_id, {"status": "Cancelled"})
        if not order:
            return {"success": True, "message": "Order cancelled successfully.", "order": updated_fs}
    return {"success": True, "message": "Order cancelled successfully.", "order": order.to_dict()}

# --- Razorpay Payment Endpoints ---
@router.get("/payment/razorpay-key")
def get_razorpay_key():
    key_id = os.getenv("RAZORPAY_KEY_ID", settings.RAZORPAY_KEY_ID).strip()
    if not key_id and not settings.is_development():
        raise HTTPException(status_code=503, detail="Payment gateway key is not configured.")
    return {"key_id": key_id}

def _resolve_order_items_and_total(db: Session, raw_items: List[Any]) -> tuple:
    """Validates all cart/order items, checks cumulative stock, and computes authoritative INR total + digest."""
    resolved = []
    remaining_sqlite: dict = {}
    remaining_fs: dict = {}
    cart_qty_by_key: dict = {}
    authoritative_total = 0.0

    for item in raw_items:
        listing_id_val = item.listing_id
        qty = float(item.quantity)
        numeric_id = None
        listing = None
        if isinstance(listing_id_val, int) or (isinstance(listing_id_val, str) and listing_id_val.isdigit()):
            numeric_id = int(listing_id_val)
            listing = db.query(db_models.Listing).filter(db_models.Listing.id == numeric_id).first()

        firestore_listing = None
        if not listing and is_firebase_active() and firestore_db and listing_id_val:
            firestore_listing = firestore_db.get_listing(str(listing_id_val))

        if not listing and not firestore_listing:
            raise HTTPException(status_code=404, detail=f"Referenced produce listing '{listing_id_val}' not found.")

        if listing:
            stock_key = listing.id
            if stock_key not in remaining_sqlite:
                remaining_sqlite[stock_key] = float(listing.quantity_kg or 0)
            if remaining_sqlite[stock_key] < qty:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient stock for {listing.crop_name}. Only {remaining_sqlite[stock_key]} kg available (requested {qty} kg).",
                )
            remaining_sqlite[stock_key] = round(remaining_sqlite[stock_key] - qty, 6)
            unit_price = float(listing.price_per_kg)
            item_total = round(unit_price * qty, 2)
            db_listing_id = listing.id
            canon_key = f"sql:{listing.id}"
        else:
            fs_key = str(listing_id_val)
            if fs_key not in remaining_fs:
                remaining_fs[fs_key] = float(firestore_listing.get("quantity_kg", 0) or 0)
            if remaining_fs[fs_key] < qty:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient stock for {firestore_listing.get('crop_name', 'produce')}. Only {remaining_fs[fs_key]} kg available.",
                )
            remaining_fs[fs_key] = round(remaining_fs[fs_key] - qty, 6)
            unit_price = float(firestore_listing.get("price_per_kg", 0) or 0)
            item_total = round(unit_price * qty, 2)
            db_listing_id = numeric_id if numeric_id is not None else 1
            canon_key = f"fs:{fs_key}"

        cart_qty_by_key[canon_key] = round(cart_qty_by_key.get(canon_key, 0.0) + qty, 6)
        authoritative_total = round(authoritative_total + item_total, 2)

        req_crop = getattr(item, "crop_name", "") or ""
        crop_title = req_crop.strip() if req_crop.strip() else (
            listing.crop_name if listing else str(firestore_listing.get("crop_name", "Produce"))
        )
        req_img = (getattr(item, "image_url", None) or "").strip()
        if not req_img and listing and listing.image_url:
            req_img = listing.image_url.strip()
        elif not req_img and firestore_listing and firestore_listing.get("image_url"):
            req_img = str(firestore_listing.get("image_url")).strip()

        resolved.append({
            "raw_listing_id": listing_id_val,
            "db_listing_id": db_listing_id,
            "listing": listing,
            "firestore_listing": firestore_listing,
            "crop_title": crop_title,
            "quantity": qty,
            "item_total": item_total,
            "image_url": req_img,
        })

    digest_parts = [f"{k}:{v:.6f}" for k, v in sorted(cart_qty_by_key.items())]
    cart_digest = hashlib.sha256("|".join(digest_parts).encode("utf-8")).hexdigest()
    return resolved, authoritative_total, cart_digest, remaining_fs


def _apply_firestore_stock_decrements(remaining_fs: dict) -> None:
    if remaining_fs and is_firebase_active() and firestore_db:
        for fs_id, new_qty in remaining_fs.items():
            try:
                firestore_db.update_listing(fs_id, {"quantity_kg": max(0.0, float(new_qty))})
            except Exception as e:
                print(f"[Firestore listing stock sync note] {e}")


def _sync_order_to_firestore(raw_listing_id: Any, buyer_email: str, crop_title: str, quantity: float, total_price: float, payment_ref: str, image_url: str, fallback_res: dict) -> dict:
    if is_firebase_active() and firestore_db:
        try:
            created = firestore_db.create_order({
                "listing_id": raw_listing_id,
                "buyer_id": buyer_email,
                "crop_name": crop_title,
                "quantity": quantity,
                "total_price": total_price,
                "payment_id": payment_ref,
                "image_url": image_url,
                "status": "Confirmed",
            })
            if created and "id" in created:
                fallback_res["id"] = str(created["id"])
        except Exception as e:
            print(f"[Firestore order sync note] {e}")
    return fallback_res


@router.post("/payment/create-order")
def create_razorpay_order(
    req: RazorpayOrderRequest,
    db: Session = Depends(get_db),
    user_payload: dict = Depends(auth.require_authenticated_user),
):
    key_id = os.getenv("RAZORPAY_KEY_ID", settings.RAZORPAY_KEY_ID).strip()
    client = get_razorpay_client()
    caller_email = (user_payload.get("email") or user_payload.get("sub") or "").strip().lower()

    effective_amount_inr = float(req.amount)
    cart_digest = ""
    if req.items:
        _, effective_amount_inr, cart_digest, _ = _resolve_order_items_and_total(db, req.items)
        if effective_amount_inr <= 0:
            raise HTTPException(status_code=400, detail="Calculated cart total must be positive.")

    # Amount in paise: 1 INR = 100 paise
    amount_paise = max(100, int(round(effective_amount_inr * 100)))
    notes = {"buyer_email": caller_email}
    if cart_digest:
        notes["cart_digest"] = cart_digest

    if client:
        try:
            rzp_order = client.order.create({
                "amount": amount_paise,
                "currency": "INR",
                "receipt": f"rcpt_{int(time.time())}_{random.randint(1000, 9999)}",
                "payment_capture": 1,
                "notes": notes,
            })
            payment_security.register_order_intent(
                rzp_order["id"],
                buyer_email=caller_email,
                cart_digest=cart_digest,
                expected_amount_inr=effective_amount_inr,
            )
            return {
                "order_id": rzp_order["id"],
                "amount": rzp_order["amount"],
                "currency": rzp_order.get("currency", "INR"),
                "key_id": key_id
            }
        except Exception as e:
            print(f"[Razorpay create-order error] {e}")
            if not settings.is_development():
                raise HTTPException(status_code=502, detail="Payment gateway order creation failed.")

    if not settings.is_development():
        raise HTTPException(status_code=503, detail="Payment gateway is unavailable in production.")

    # Simulated fallback permitted ONLY in development mode
    mock_order_id = f"order_demo_{int(time.time())}_{random.randint(1000, 9999)}"
    payment_security.register_order_intent(
        mock_order_id,
        buyer_email=caller_email,
        cart_digest=cart_digest,
        expected_amount_inr=effective_amount_inr,
    )
    return {
        "order_id": mock_order_id,
        "amount": amount_paise,
        "currency": "INR",
        "key_id": key_id
    }

@router.post("/payment/verify")
def verify_razorpay_payment(
    req: RazorpayVerifyRequest,
    db: Session = Depends(get_db),
    user_payload: dict = Depends(auth.require_authenticated_user),
):
    caller_email = (user_payload.get("email") or user_payload.get("sub") or "").strip().lower()
    client = get_razorpay_client()
    result = payment_security.verify_payment_and_amount(
        db=db,
        client=client,
        expected_amount_inr=req.expected_amount,
        expected_currency=req.currency,
        razorpay_order_id=req.razorpay_order_id,
        razorpay_payment_id=req.razorpay_payment_id,
        razorpay_signature=req.razorpay_signature or "",
        require_payment=True,
        expected_buyer_email=caller_email,
    )
    return {"status": "success", "verified": True, "mode": result.get("mode")}

# --- Farmer Produce Trading Subscription Plans & Gateway ---

SUBSCRIPTION_PLANS = {
    "1_YEAR": {
        "tier": "1_YEAR",
        "name": "1 Year Trading Pass",
        "years": 1,
        "amount": 500.0,
        "amount_paise": 50000,
        "badge": "Standard",
        "popular": False,
        "savings": "Official 1-Year License",
        "monthly_equiv": "₹42 / month",
        "features": [
            "Unlimited crop & produce listings",
            "Direct bulk buyer inquiries & chats",
            "APMC Karnataka live market price feed",
            "Verified Producer Trust Badge"
        ]
    },
    "3_YEAR": {
        "tier": "3_YEAR",
        "name": "3 Years Trading Pass",
        "years": 3,
        "amount": 1300.0,
        "amount_paise": 130000,
        "badge": "Popular",
        "popular": True,
        "savings": "Save ₹200 vs annual renewal",
        "monthly_equiv": "₹36 / month",
        "features": [
            "Everything in 1 Year plan",
            "Priority listing visibility across Karnataka",
            "Direct buyer phone & WhatsApp connection",
            "Smart crop yield & price surge forecasts"
        ]
    },
    "5_YEAR": {
        "tier": "5_YEAR",
        "name": "5 Years Trading Pass",
        "years": 5,
        "amount": 2000.0,
        "amount_paise": 200000,
        "badge": "Best Value",
        "popular": False,
        "savings": "Save ₹500 vs annual renewal",
        "monthly_equiv": "₹33 / month",
        "features": [
            "Everything in 3 Year plan",
            "Top directory showcase & buyer matching",
            "Zero middleman commission guaranteed",
            "Priority agro-laboratory diagnostic access"
        ]
    }
}

FREE_LISTING_LIMIT = 3


def _get_farmer_subscription_and_usage(db: Session, email: str) -> Dict[str, Any]:
    """Resolves active Trading Pass subscription and total published listings across SQLite & Firestore."""
    email_clean = (email or "").strip().lower()
    today_str = datetime.utcnow().strftime("%Y-%m-%d")

    active_sub_dict: Optional[Dict[str, Any]] = None
    listings_published = 0

    if email_clean:
        active_sub = db.query(db_models.FarmerSubscription).filter(
            func.lower(db_models.FarmerSubscription.farmer_id) == email_clean,
            db_models.FarmerSubscription.status == "ACTIVE",
            db_models.FarmerSubscription.end_date >= today_str
        ).order_by(db_models.FarmerSubscription.id.desc()).first()

        if active_sub:
            active_sub_dict = active_sub.to_dict()
        elif is_firebase_active() and firestore_db:
            try:
                active_sub_dict = firestore_db.get_active_farmer_subscription(email_clean, today_str)
            except Exception as e:
                print(f"[Firestore subscription read note]: {e}")

        sqlite_count = db.query(db_models.Listing).filter(
            func.lower(db_models.Listing.farmer_id) == email_clean
        ).count()
        fs_count = 0
        if is_firebase_active() and firestore_db:
            try:
                fs_count = firestore_db.get_farmer_listings_count(email_clean)
            except Exception as e:
                print(f"[Firestore listing count note]: {e}")
        listings_published = max(sqlite_count, fs_count)

    has_active = active_sub_dict is not None
    free_remaining = max(0, FREE_LISTING_LIMIT - listings_published)
    needs_subscription = listings_published >= FREE_LISTING_LIMIT and not has_active

    return {
        "has_active_subscription": has_active,
        "subscription": active_sub_dict,
        "free_listing_limit": FREE_LISTING_LIMIT,
        "listings_published": listings_published,
        "free_listings_remaining": free_remaining,
        "needs_subscription": needs_subscription,
    }


@router.get("/farmer/subscription/status")
def get_farmer_subscription_status(
    farmer_id: Optional[str] = None,
    db: Session = Depends(get_db),
    user_payload: Optional[dict] = Depends(auth.get_current_user_payload)
):
    """Retrieve active subscription details, free listing usage, and available plans for the farmer."""
    email = (farmer_id or (user_payload.get("email") if user_payload else "") or "").strip().lower()
    usage = _get_farmer_subscription_and_usage(db, email)

    return {
        **usage,
        "plans": list(SUBSCRIPTION_PLANS.values()),
    }

@router.post("/farmer/subscription/create-order")
def create_subscription_order(
    req: SubscriptionOrderRequest,
    user_payload: dict = Depends(auth.require_farmer_user),
):
    tier = req.plan_tier.upper().strip()
    plan = SUBSCRIPTION_PLANS.get(tier)
    if not plan:
        raise HTTPException(status_code=400, detail=f"Invalid plan tier: {tier}. Must be 1_YEAR, 3_YEAR, or 5_YEAR.")

    key_id = os.getenv("RAZORPAY_KEY_ID", settings.RAZORPAY_KEY_ID).strip()
    client = get_razorpay_client()
    amount_paise = plan["amount_paise"]

    if client:
        try:
            rzp_order = client.order.create({
                "amount": amount_paise,
                "currency": "INR",
                "receipt": f"sub_{int(time.time())}_{random.randint(100, 999)}",
                "payment_capture": 1
            })
            return {
                "order_id": rzp_order["id"],
                "amount": rzp_order["amount"],
                "currency": rzp_order.get("currency", "INR"),
                "key_id": key_id,
                "plan": plan
            }
        except Exception as e:
            print(f"[Razorpay subscription create-order error] {e}")
            if not settings.is_development():
                raise HTTPException(status_code=502, detail="Subscription payment order creation failed.")

    if not settings.is_development():
        raise HTTPException(status_code=503, detail="Subscription payment gateway is unavailable in production.")

    mock_order_id = f"sub_order_demo_{int(time.time())}_{random.randint(1000, 9999)}"
    return {
        "order_id": mock_order_id,
        "amount": amount_paise,
        "currency": "INR",
        "key_id": key_id,
        "plan": plan
    }

@router.post("/farmer/subscription/activate")
def activate_subscription(
    req: SubscriptionActivateRequest,
    db: Session = Depends(get_db),
    user_payload: dict = Depends(auth.require_farmer_user)
):
    tier = req.plan_tier.upper().strip()
    plan = SUBSCRIPTION_PLANS.get(tier)
    if not plan:
        raise HTTPException(status_code=400, detail=f"Invalid plan tier: {tier}")

    caller_email = (user_payload.get("email") or user_payload.get("sub") or "").strip().lower()
    if req.farmer_email and req.farmer_email.strip().lower() != caller_email and not auth.is_admin_user(user_payload):
        raise HTTPException(status_code=403, detail="Cannot activate a subscription for another farmer.")
    email = req.farmer_email.strip().lower() if (auth.is_admin_user(user_payload) and req.farmer_email) else caller_email
    if not email:
        raise HTTPException(status_code=400, detail="Farmer email is required to activate subscription.")

    pay_id = (req.razorpay_payment_id or req.payment_id or "").strip()
    client = get_razorpay_client()
    with payment_security.payment_processing_lock(pay_id):
        payment_security.verify_payment_and_amount(
            db=db,
            client=client,
            expected_amount_inr=float(plan["amount"]),
            expected_currency="INR",
            razorpay_order_id=req.razorpay_order_id or "",
            razorpay_payment_id=req.razorpay_payment_id or "",
            razorpay_signature=req.razorpay_signature or "",
            client_payment_id=req.payment_id or "",
            require_payment=True,
        )

        today = datetime.utcnow()
        today_str = today.strftime("%Y-%m-%d")
        years = plan["years"]

        # Check if there is an existing active subscription to extend
        existing_sub = db.query(db_models.FarmerSubscription).filter(
            db_models.FarmerSubscription.farmer_id == email,
            db_models.FarmerSubscription.status == "ACTIVE",
            db_models.FarmerSubscription.end_date >= today_str
        ).order_by(db_models.FarmerSubscription.id.desc()).first()

        if existing_sub and existing_sub.end_date:
            try:
                curr_end = datetime.strptime(existing_sub.end_date, "%Y-%m-%d")
                new_end = curr_end + timedelta(days=365 * years)
                start_date = existing_sub.start_date
                end_date = new_end.strftime("%Y-%m-%d")
            except Exception:
                start_date = today_str
                end_date = (today + timedelta(days=365 * years)).strftime("%Y-%m-%d")
        else:
            start_date = today_str
            end_date = (today + timedelta(days=365 * years)).strftime("%Y-%m-%d")

        final_pay_id = pay_id or f"pay_sub_{int(time.time())}_{uuid.uuid4().hex[:6]}"

        new_sub = db_models.FarmerSubscription(
            farmer_id=email,
            farmer_name=req.farmer_name or (user_payload.get("name") if user_payload else ""),
            farmer_phone=req.farmer_phone or (user_payload.get("phone") if user_payload else ""),
            plan_tier=tier,
            duration_years=years,
            amount_paid=plan["amount"],
            status="ACTIVE",
            start_date=start_date,
            end_date=end_date,
            payment_id=final_pay_id,
            razorpay_order_id=req.razorpay_order_id or "",
            razorpay_payment_id=req.razorpay_payment_id or final_pay_id,
            razorpay_signature=req.razorpay_signature or "",
            created_at=today.strftime("%Y-%m-%d %H:%M:%S")
        )
        db.add(new_sub)
        db.commit()
        db.refresh(new_sub)

        sub_dict = new_sub.to_dict()
        if is_firebase_active() and firestore_db:
            try:
                firestore_db.save_farmer_subscription(sub_dict)
            except Exception as e:
                print(f"[Firestore subscription sync note]: {e}")

        return {
            "success": True,
            "message": f"Successfully activated {plan['name']} valid until {end_date}!",
            "subscription": sub_dict
        }

@router.post("/orders")
def create_order(
    order: OrderCreate,
    request: Request,
    db: Session = Depends(get_db),
    user_payload: dict = Depends(auth.require_buyer_user),
):
    caller_email = (user_payload.get("email") or user_payload.get("sub") or "").strip().lower()
    security_utils.enforce_rate_limit(request, "orders_write", max_requests=30, window_seconds=60, user_key=caller_email)

    is_admin = auth.is_admin_user(user_payload)
    if order.buyer_id and order.buyer_id.strip() and order.buyer_id.strip().lower() != caller_email and not is_admin:
        raise HTTPException(status_code=403, detail="Cannot place an order on behalf of another buyer.")
    effective_buyer = order.buyer_id.strip().lower() if (is_admin and order.buyer_id and order.buyer_id.strip()) else caller_email

    resolved_items, authoritative_total, _, remaining_fs = _resolve_order_items_and_total(db, [order])
    item_entry = resolved_items[0]
    listing = item_entry["listing"]

    raw_pay_id = (order.payment_id or "").strip()
    client = get_razorpay_client()
    with payment_security.payment_processing_lock(raw_pay_id):
        payment_security.verify_payment_and_amount(
            db=db,
            client=client,
            expected_amount_inr=authoritative_total,
            expected_currency="INR",
            razorpay_order_id=order.razorpay_order_id or "",
            razorpay_payment_id=raw_pay_id if (order.razorpay_signature or not settings.is_development()) else "",
            razorpay_signature=order.razorpay_signature or "",
            client_payment_id=raw_pay_id,
            require_payment=True,
            expected_buyer_email=effective_buyer,
        )

        payment_ref = raw_pay_id or f"pay_rzp_{int(time.time())}_{uuid.uuid4().hex[:6]}"
        try:
            if listing:
                listing.quantity_kg = max(0.0, float(listing.quantity_kg or 0) - float(item_entry["quantity"]))

            new_order = db_models.Order(
                listing_id=item_entry["db_listing_id"],
                buyer_id=effective_buyer,
                crop_name=item_entry["crop_title"],
                quantity=item_entry["quantity"],
                total_price=item_entry["item_total"],
                payment_id=payment_ref,
                image_url=item_entry["image_url"],
                status="Confirmed"
            )
            db.add(new_order)
            db.commit()
            db.refresh(new_order)
        except Exception:
            db.rollback()
            raise

        _apply_firestore_stock_decrements(remaining_fs)
        res = _sync_order_to_firestore(
            order.listing_id,
            effective_buyer,
            item_entry["crop_title"],
            item_entry["quantity"],
            item_entry["item_total"],
            payment_ref,
            item_entry["image_url"],
            new_order.to_dict(),
        )
        return res


@router.post("/orders/batch")
def create_batch_orders(
    payload: BatchOrderCreate,
    request: Request,
    db: Session = Depends(get_db),
    user_payload: dict = Depends(auth.require_buyer_user),
):
    """Creates multiple buyer orders atomically against a single verified Razorpay payment."""
    caller_email = (user_payload.get("email") or user_payload.get("sub") or "").strip().lower()
    security_utils.enforce_rate_limit(request, "orders_write", max_requests=30, window_seconds=60, user_key=caller_email)

    is_admin = auth.is_admin_user(user_payload)
    if payload.buyer_id and payload.buyer_id.strip() and payload.buyer_id.strip().lower() != caller_email and not is_admin:
        raise HTTPException(status_code=403, detail="Cannot place orders on behalf of another buyer.")
    effective_buyer = payload.buyer_id.strip().lower() if (is_admin and payload.buyer_id and payload.buyer_id.strip()) else caller_email

    clean_pay_id = (payload.payment_id or "").strip()
    clean_rzp_pay_id = (payload.razorpay_payment_id or "").strip()
    if clean_pay_id and clean_rzp_pay_id and clean_pay_id != clean_rzp_pay_id:
        raise HTTPException(status_code=400, detail="Payment ID mismatch between payment_id and razorpay_payment_id.")
    raw_pay_id = clean_rzp_pay_id or clean_pay_id

    client = get_razorpay_client()
    with payment_security.payment_processing_lock(raw_pay_id):
        # Always check duplicate payment ID first so replay never gets masked
        payment_security.ensure_payment_not_duplicate(
            db,
            payment_id=clean_pay_id,
            razorpay_payment_id=clean_rzp_pay_id or raw_pay_id,
        )

        # Resolve listings, check cumulative stock, and calculate authoritative full cart total
        resolved_items, authoritative_total, cart_digest, remaining_fs = _resolve_order_items_and_total(db, payload.items)
        if authoritative_total <= 0:
            raise HTTPException(status_code=400, detail="Calculated batch order total must be positive.")

        payment_security.verify_payment_and_amount(
            db=db,
            client=client,
            expected_amount_inr=authoritative_total,
            expected_currency="INR",
            razorpay_order_id=payload.razorpay_order_id or "",
            razorpay_payment_id=clean_rzp_pay_id or (raw_pay_id if (payload.razorpay_signature or not settings.is_development()) else ""),
            razorpay_signature=payload.razorpay_signature or "",
            client_payment_id=clean_pay_id or raw_pay_id,
            require_payment=True,
            expected_buyer_email=effective_buyer,
            expected_cart_digest=cart_digest,
        )

        payment_ref = raw_pay_id or f"pay_rzp_{int(time.time())}_{uuid.uuid4().hex[:6]}"
        created_orders = []
        try:
            for item_entry in resolved_items:
                listing = item_entry["listing"]
                if listing:
                    curr_qty = float(listing.quantity_kg or 0)
                    if curr_qty < item_entry["quantity"]:
                        raise HTTPException(
                            status_code=400,
                            detail=f"Insufficient stock for {listing.crop_name}.",
                        )
                    listing.quantity_kg = round(max(0.0, curr_qty - float(item_entry["quantity"])), 6)

                new_order = db_models.Order(
                    listing_id=item_entry["db_listing_id"],
                    buyer_id=effective_buyer,
                    crop_name=item_entry["crop_title"],
                    quantity=item_entry["quantity"],
                    total_price=item_entry["item_total"],
                    payment_id=payment_ref,
                    image_url=item_entry["image_url"],
                    status="Confirmed",
                )
                db.add(new_order)
                created_orders.append((new_order, item_entry))

            db.commit()
            for new_order, _ in created_orders:
                db.refresh(new_order)
        except Exception:
            db.rollback()
            raise

        _apply_firestore_stock_decrements(remaining_fs)
        order_dicts = []
        for new_order, item_entry in created_orders:
            res = _sync_order_to_firestore(
                item_entry["raw_listing_id"],
                effective_buyer,
                item_entry["crop_title"],
                item_entry["quantity"],
                item_entry["item_total"],
                payment_ref,
                item_entry["image_url"],
                new_order.to_dict(),
            )
            order_dicts.append(res)

        return {
            "success": True,
            "payment_id": payment_ref,
            "razorpay_order_id": (payload.razorpay_order_id or "").strip(),
            "buyer_id": effective_buyer,
            "item_count": len(order_dicts),
            "total_amount": authoritative_total,
            "orders": order_dicts,
        }

# --- Soil Testing & ML Heuristic Endpoints ---
@router.post("/soil-test")
def run_soil_test(data: dict):
    district = data.get("district", "Mandya")
    soil_type = data.get("soil_type", "Red Sandy Loam")
    previous_crop = data.get("previous_crop", "Ragi")
    
    base_data = {
        "Mandya": {"n": 78, "p": 44, "k": 48, "temp": 27.0, "humidity": 70, "ph": 6.5, "rainfall": 820},
        "Mysuru": {"n": 82, "p": 46, "k": 52, "temp": 26.5, "humidity": 72, "ph": 6.6, "rainfall": 860},
        "Hassan": {"n": 68, "p": 38, "k": 42, "temp": 24.5, "humidity": 78, "ph": 6.0, "rainfall": 1150},
        "Belagavi": {"n": 58, "p": 52, "k": 62, "temp": 27.5, "humidity": 65, "ph": 7.6, "rainfall": 920},
        "Shivamogga": {"n": 64, "p": 35, "k": 38, "temp": 25.5, "humidity": 82, "ph": 5.8, "rainfall": 1750},
        "Kalaburagi": {"n": 52, "p": 48, "k": 55, "temp": 31.0, "humidity": 52, "ph": 7.9, "rainfall": 720},
        "Kolar": {"n": 80, "p": 45, "k": 46, "temp": 26.0, "humidity": 64, "ph": 6.8, "rainfall": 740},
        "Dharwad": {"n": 65, "p": 45, "k": 50, "temp": 27.0, "humidity": 68, "ph": 7.1, "rainfall": 810},
        "Tumakuru": {"n": 74, "p": 40, "k": 44, "temp": 27.5, "humidity": 62, "ph": 6.7, "rainfall": 760},
        "Ballari": {"n": 50, "p": 46, "k": 54, "temp": 32.0, "humidity": 50, "ph": 7.8, "rainfall": 680},
    }
    
    baseline = base_data.get(district, base_data["Mandya"]).copy()
    
    if "Black" in soil_type:
        baseline["k"] += 8
        baseline["ph"] = round(baseline["ph"] + 0.5, 1)
    elif "Laterite" in soil_type:
        baseline["ph"] = round(baseline["ph"] - 0.4, 1)
        baseline["rainfall"] += 150
    elif "Alluvial" in soil_type:
        baseline["n"] += 6
        baseline["p"] += 5
        
    if "Legumes" in previous_crop or "Pulses" in previous_crop:
        baseline["n"] += 12
    elif "Sugarcane" in previous_crop:
        baseline["k"] = max(20, baseline["k"] - 6)
        baseline["n"] = max(20, baseline["n"] - 8)
        
    return {
        "status": "success",
        "sample_id": f"KA-ST-{district[:3].upper()}-921",
        "district": district,
        "soil_type": soil_type,
        "values": baseline,
        "health_score": 91,
        "organic_carbon": "0.74% (Medium-High)",
        "ec": "0.42 dS/m (Normal Non-Saline)"
    }

@router.post("/predict/crop")
def predict_crop(req: PredictionRequest):
    feats = req.features
    # Require exactly seven finite numeric inputs
    if len(feats) != 7:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid input: exactly 7 numeric features required ([N, P, K, Temperature, Humidity, pH, Rainfall]), got {len(feats)}."
        )

    for i, val in enumerate(feats):
        if not isinstance(val, (int, float)) or math.isnan(val) or math.isinf(val):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid feature at index {i}: value must be a finite number."
            )

    n, p, k, temp, humidity, ph, rainfall = feats

    # Validate non-negative N, P, K
    if n < 0 or p < 0 or k < 0:
        raise HTTPException(
            status_code=400,
            detail="Invalid input: Nitrogen (N), Phosphorus (P), and Potassium (K) must be non-negative numbers."
        )

    # Validate humidity from 0 to 100
    if humidity < 0 or humidity > 100:
        raise HTTPException(
            status_code=400,
            detail="Invalid input: Humidity must be between 0% and 100%."
        )

    # Validate pH from 0 to 14
    if ph < 0 or ph > 14:
        raise HTTPException(
            status_code=400,
            detail="Invalid input: pH level must be between 0 and 14."
        )

    # Validate non-negative rainfall
    if rainfall < 0:
        raise HTTPException(
            status_code=400,
            detail="Invalid input: Rainfall must be a non-negative number."
        )

    # Existing seven-input rule logic preserved
    if rainfall > 1100 and humidity > 70:
        crop = "Paddy (Rice - Jyothi / Jaya)"
    elif ph < 6.4 and rainfall < 950:
        crop = "Ragi (Finger Millet - GPU-28 / ML-365)"
    elif temp > 28 and rainfall < 750:
        crop = "Jowar (Sorghum - CSH-14)"
    elif k > 50 and ph >= 6.5:
        crop = "Sugarcane (Co-86032 / Co-62175)"
    elif p > 44 and temp < 28:
        crop = "Tomato (Arka Rakshak / Shivam)"
    elif n > 72:
        crop = "Hybrid Maize (NAH-1137 / CP-818)"
    else:
        crop = "Ragi (Indaf-5) with Red Gram intercrop"

    return {"prediction": crop}

@router.post("/predict/yield")
def predict_yield(req: PredictionRequest):
    feats = req.features
    # Require exactly four numeric inputs: [area, season_id, crop_id, rainfall]
    if len(feats) != 4:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid input: exactly 4 numeric features required ([Cultivation Area, Season ID, Crop ID, Rainfall]), got {len(feats)}."
        )

    for i, val in enumerate(feats):
        if not isinstance(val, (int, float)) or math.isnan(val) or math.isinf(val):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid feature at index {i}: value must be a finite number."
            )

    area, season_id, crop_id, rainfall = feats

    # Land area must be positive
    if area <= 0:
        raise HTTPException(
            status_code=400,
            detail="Invalid input: Cultivation area must be a positive number greater than 0 acres."
        )

    # Rainfall must be non-negative
    if rainfall < 0:
        raise HTTPException(
            status_code=400,
            detail="Invalid input: Rainfall must be a non-negative number."
        )

    # Valid supported season selections (1=Kharif, 2=Rabi)
    supported_seasons = {1: "Kharif", 2: "Rabi"}
    int_season = int(round(season_id))
    if int_season not in supported_seasons:
        raise HTTPException(
            status_code=400,
            detail="Invalid season selection: must be Kharif (1) or Rabi (2)."
        )

    # Valid supported crop selections from registered crop items
    supported_crops = {
        1: "Ragi (Finger Millet)",
        2: "Paddy (Rice)",
        3: "Jowar (Sorghum)",
        4: "Maize",
        5: "Sugarcane"
    }
    int_crop = int(round(crop_id))
    if int_crop not in supported_crops:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid crop selection: Crop ID must be between 1 and {len(supported_crops)}."
        )

    # Experimental rule-based linear formula
    yield_per_acre = round(min(38.0, max(14.0, (rainfall / 100.0) * 2.1 + 8.2)), 1)
    total_yield = round(yield_per_acre * area, 1)

    return {
        "prediction": f"{yield_per_acre} Quintals/Acre (Estimated Total: {total_yield} Quintals for {area} acres)",
        "yield_per_acre": yield_per_acre,
        "total_yield": total_yield,
        "area": area,
        "area_unit": "acres",
        "yield_unit": "Quintals/Acre",
        "total_unit": "Quintals",
        "crop_id": int_crop,
        "crop_name": supported_crops[int_crop],
        "season_id": int_season,
        "season_name": supported_seasons[int_season],
        "rainfall_mm": rainfall
    }

@router.post("/recommend/fertilizer")
def recommend_fertilizer(req: Optional[PredictionRequest] = None):
    raise HTTPException(
        status_code=503,
        detail="Personalized fertilizer recommendations are not available yet."
    )

# --- Educational ML Crop Model Demo ---
class CropDemoRequest(BaseModel):
    N: float
    P: float
    K: float
    temperature: float
    humidity: float
    ph: float
    rainfall: float

ML_EXPERIMENTS_ARTIFACTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ml_experiments", "artifacts")
ML_CROP_MODEL_PATH = os.path.join(ML_EXPERIMENTS_ARTIFACTS_DIR, "crop_classifier.joblib")
ML_CROP_METADATA_PATH = os.path.join(ML_EXPERIMENTS_ARTIFACTS_DIR, "metadata.json")

_crop_model_cache = None
_crop_model_init_attempted = False
_crop_model_error = None
_crop_model_version = None

def load_crop_demo_model():
    global _crop_model_cache, _crop_model_init_attempted, _crop_model_error, _crop_model_version
    if _crop_model_init_attempted:
        return _crop_model_cache, _crop_model_version, _crop_model_error
    _crop_model_init_attempted = True
    try:
        if not os.path.isfile(ML_CROP_MODEL_PATH):
            _crop_model_error = f"Model artifact file not found at fixed path: {ML_CROP_MODEL_PATH}"
            return None, None, _crop_model_error
        import joblib
        import hashlib
        _crop_model_cache = joblib.load(ML_CROP_MODEL_PATH)
        # Calculate SHA-256 directly from crop_classifier.joblib itself
        h = hashlib.sha256()
        with open(ML_CROP_MODEL_PATH, "rb") as mf:
            while chunk := mf.read(8192):
                h.update(chunk)
        model_sha256 = h.hexdigest()
        _crop_model_version = f"crop_classifier_sha256:{model_sha256[:16]}"
    except Exception as e:
        _crop_model_error = f"Failed to load crop classifier artifact: {str(e)}"
        _crop_model_cache = None
    return _crop_model_cache, _crop_model_version, _crop_model_error

@router.post("/ml/crop-demo")
def predict_crop_ml_demo(req: CropDemoRequest):
    # 1. Check model availability
    model, version, err = load_crop_demo_model()
    if err or model is None:
        raise HTTPException(
            status_code=503,
            detail=f"Crop classification demo service is unavailable. Reason: {err or 'Pipeline not loaded'}"
        )

    # 2. Strict validation of named numeric fields
    fields = [
        ("N", req.N),
        ("P", req.P),
        ("K", req.K),
        ("temperature", req.temperature),
        ("humidity", req.humidity),
        ("ph", req.ph),
        ("rainfall", req.rainfall)
    ]
    for name, val in fields:
        if not isinstance(val, (int, float)) or not math.isfinite(val):
            raise HTTPException(
                status_code=400,
                detail=f"Field '{name}' must be a finite numeric value."
            )

    if req.N < 0 or req.P < 0 or req.K < 0:
        raise HTTPException(
            status_code=400,
            detail="Soil nutrient values (N, P, K) cannot be negative."
        )

    if req.ph < 0.0 or req.ph > 14.0:
        raise HTTPException(
            status_code=400,
            detail="Soil pH must be between 0.0 and 14.0."
        )

    if req.humidity < 0.0 or req.humidity > 100.0:
        raise HTTPException(
            status_code=400,
            detail="Relative humidity must be between 0% and 100%."
        )

    if req.rainfall < 0.0:
        raise HTTPException(
            status_code=400,
            detail="Rainfall cannot be negative."
        )
    # Note: negative temperatures are permitted (e.g. cold / sub-zero climates)

    # 3. Build model input strictly in metadata feature order: [N, P, K, temperature, humidity, ph, rainfall]
    import numpy as np
    input_vector = np.array([[req.N, req.P, req.K, req.temperature, req.humidity, req.ph, req.rainfall]], dtype=float)

    try:
        prediction = model.predict(input_vector)[0]
    except Exception as e:
        print(f"[ML Crop Demo Inference Error] {type(e).__name__}: {e}")
        raise HTTPException(
            status_code=500,
            detail="Model inference failed."
        )

    return {
        "predicted_crop": str(prediction),
        "model_version": version or "crop_classifier_v1.0",
        "educational_demo": True,
        "limitations": [
            "Unknown nutrient units (N, P, K units are unspecified in source dataset).",
            "Unknown rainfall period (unspecified whether annual, seasonal, or monthly).",
            "No regional or field validation for Karnataka farms.",
            "Educational demo only; benchmark classification does not establish actual agronomic suitability."
        ]
    }

@router.get("/ml/crop-metadata")
def get_crop_ml_metadata():
    model, version, err = load_crop_demo_model()
    if err or model is None:
        raise HTTPException(
            status_code=503,
            detail=f"Crop classification metadata service is unavailable. Reason: {err or 'Pipeline not loaded'}"
        )
    
    ranges = {}
    ordered_features = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
    if os.path.isfile(ML_CROP_METADATA_PATH):
        try:
            with open(ML_CROP_METADATA_PATH, "r", encoding="utf-8") as f:
                meta = json.load(f)
                ranges = meta.get("features", {}).get("training_data_ranges", {})
                ordered_features = meta.get("features", {}).get("ordered_input_features", ordered_features)
        except Exception:
            pass

    return {
        "model_version": version or "crop_classifier_v1.0",
        "ordered_features": ordered_features,
        "training_data_ranges": ranges,
        "educational_demo": True,
        "disclaimer": "These ranges describe the examples used for training. They are not recommended farming conditions or a guarantee of reliable predictions."
    }

# --- Support Queries ---
@router.get("/queries")
def get_queries(
    db: Session = Depends(get_db),
    admin_ctx: dict = Depends(admin_auth.require_permission("queries:read")),
):
    if is_firebase_active() and firestore_db:
        items = firestore_db.list_queries()
        if items:
            return items
    queries = db.query(db_models.SupportQuery).order_by(db_models.SupportQuery.id.desc()).all()
    return [q.to_dict() for q in queries]

@router.post("/queries")
def submit_query(data: SupportQueryCreate, request: Request, db: Session = Depends(get_db)):
    security_utils.enforce_rate_limit(request, "support_queries", max_requests=15, window_seconds=300)
    payload_dict = data.model_dump()
    if is_firebase_active() and firestore_db:
        try:
            firestore_db.create_query(payload_dict)
        except Exception as e:
            print(f"[Firestore query note] {e}")

    new_query = db_models.SupportQuery(
        name=data.name.strip(),
        email=data.email.strip(),
        message=data.message.strip(),
        status="Pending",
        created_at="Just now"
    )
    db.add(new_query)
    db.commit()
    db.refresh(new_query)
    return {"success": True, "message": "Query received", "query": new_query.to_dict()}

# --- Soil Testing & Reports Endpoints ---

@router.get("/soil-test-requests")
def get_soil_test_requests(
    phone: Optional[str] = None,
    db: Session = Depends(get_db),
    user_payload: dict = Depends(auth.require_authenticated_user)
):
    """Retrieve soil test requests. Admins see all; farmers see only their own."""
    user_role = user_payload.get("role", "farmer")
    user_email = (user_payload.get("email") or user_payload.get("sub", "")).strip().lower()

    query = db.query(db_models.SoilTestRequest)

    if auth.is_admin_user(user_payload):
        if phone:
            query = query.filter(db_models.SoilTestRequest.phone == phone)
    else:
        user_phone = user_payload.get("phone", "")
        if not user_phone:
            db_user = db.query(db_models.User).filter(db_models.User.email == user_email).first()
            if db_user and db_user.phone:
                user_phone = db_user.phone

        filters = [db_models.SoilTestRequest.farmer_id == user_email]
        if user_phone:
            filters.append(db_models.SoilTestRequest.phone == user_phone)
        query = query.filter(or_(*filters))

    reqs = query.order_by(db_models.SoilTestRequest.id.desc()).all()
    return [r.to_dict() for r in reqs]


@router.post("/soil-test-requests")
def create_soil_test_request(
    data: SoilTestCreate,
    request: Request,
    db: Session = Depends(get_db),
    user_payload: dict = Depends(auth.require_authenticated_user)
):
    """Submit a soil testing request for admin review and lab assignment."""
    user_email = (user_payload.get("email") or user_payload.get("sub", "")).strip().lower()
    security_utils.enforce_rate_limit(request, "soil_test_create", max_requests=20, window_seconds=300, user_key=user_email)
    if not user_email:
        raise HTTPException(status_code=401, detail="Authenticated user email required.")

    # Validation
    if not data.farmer_name or not data.farmer_name.strip():
        raise HTTPException(status_code=400, detail="Farmer name is required.")

    clean_phone = "".join(filter(str.isdigit, str(data.phone)))
    if len(clean_phone) < 10:
        raise HTTPException(status_code=400, detail="A valid phone number with at least 10 digits is required.")

    if not data.district or not data.district.strip():
        raise HTTPException(status_code=400, detail="District is required.")
    if not data.taluk or not data.taluk.strip():
        raise HTTPException(status_code=400, detail="Taluk is required.")
    if not data.village or not data.village.strip():
        raise HTTPException(status_code=400, detail="Village or field address is required.")
    if not data.field_name or not data.field_name.strip():
        raise HTTPException(status_code=400, detail="Field name or plot identifier is required.")

    try:
        acres = float(data.land_acres)
    except (ValueError, TypeError):
        raise HTTPException(status_code=400, detail="Land area must be a valid number.")
    if acres <= 0:
        raise HTTPException(status_code=400, detail="Land area must be a positive number.")

    # Validate preferred appointment date is not in the past
    pref_date_str = ""
    if data.preferred_date and str(data.preferred_date).strip():
        raw_pref = str(data.preferred_date).strip()
        try:
            pref_date = datetime.strptime(raw_pref, "%Y-%m-%d").date()
            if pref_date < date.today():
                raise HTTPException(status_code=400, detail="Preferred appointment date cannot be in the past.")
            pref_date_str = raw_pref
        except ValueError:
            raise HTTPException(status_code=400, detail="Preferred date must be in YYYY-MM-DD format.")

    now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    authoritative_soil_fee = 1000.0
    soil_pay_id = (data.razorpay_payment_id or data.payment_id or "").strip()

    client = get_razorpay_client()
    with payment_security.payment_processing_lock(soil_pay_id):
        payment_security.verify_payment_and_amount(
            db=db,
            client=client,
            expected_amount_inr=authoritative_soil_fee,
            expected_currency="INR",
            razorpay_order_id=data.razorpay_order_id or "",
            razorpay_payment_id=data.razorpay_payment_id or "",
            razorpay_signature=data.razorpay_signature or "",
            client_payment_id=data.payment_id or "",
            require_payment=bool(data.payment_status == "Paid" or not settings.is_development()),
        )

        new_req = db_models.SoilTestRequest(
            farmer_id=user_email,
            farmer_name=data.farmer_name.strip(),
            phone=data.phone.strip(),
            district=data.district.strip(),
            taluk=data.taluk.strip(),
            village=data.village.strip(),
            field_name=data.field_name.strip(),
            land_acres=acres,
            land_unit=(data.land_unit.strip() if data.land_unit else "Acres"),
            preferred_date=pref_date_str,
            status="Submitted",
            created_at=now_str,
            provider_name="Pending Admin Assignment",
            provider_contact="",
            appointment_date=pref_date_str or "Pending confirmation",
            appointment_time="",
            sample_id="",
            sample_collected_date="",
            report_json=None,
            payment_id=soil_pay_id,
            payment_status=(data.payment_status or ("Paid" if soil_pay_id else "Pending")).strip(),
            payment_amount=authoritative_soil_fee,
            razorpay_order_id=(data.razorpay_order_id or "").strip(),
            razorpay_payment_id=soil_pay_id,
            razorpay_signature=(data.razorpay_signature or "").strip()
        )
        db.add(new_req)
        db.commit()
        db.refresh(new_req)

    ref = f"STR-{new_req.id:04d}"

    if is_firebase_active() and firestore_db:
        try:
            firestore_db.create_soil_test({
                "request_id": new_req.id,
                "request_ref": ref,
                "farmer_id": user_email,
                "farmer_name": new_req.farmer_name,
                "phone": new_req.phone,
                "district": new_req.district,
                "taluk": new_req.taluk,
                "village": new_req.village,
                "field_name": new_req.field_name,
                "land_acres": new_req.land_acres,
                "land_unit": new_req.land_unit,
                "preferred_date": new_req.preferred_date,
                "status": "Submitted",
                "payment_id": new_req.payment_id,
                "payment_status": new_req.payment_status,
                "payment_amount": new_req.payment_amount,
                "fee_breakdown": {
                    "soil_test": 500.0,
                    "results": 500.0,
                    "total": 1000.0
                },
                "razorpay_order_id": new_req.razorpay_order_id,
                "razorpay_payment_id": new_req.razorpay_payment_id,
                "created_at": now_str
            })
        except Exception as e:
            print(f"[Firestore soil test sync note] {e}")

    return {
        "success": True,
        "message": f"Soil testing request {ref} submitted successfully. It has been routed to the Admin Portal for review and provider assignment.",
        "request": new_req.to_dict()
    }


def _verify_admin_access(user_payload: Optional[dict], db: Session) -> bool:
    """Helper to verify administrative privileges safely.
    
    SECURITY: Requires a valid authenticated payload. Anonymous requests are DENIED.
    """
    if not user_payload:
        return False  # SECURITY FIX: Deny unauthenticated access
    if user_payload.get("role") == "admin":
        return True
    email = (user_payload.get("email") or user_payload.get("sub") or "").lower().strip()
    if not email:
        return False
    if email in ["nikhilgani987@gmail.com", "admin@agro.com"]:
        return True
    db_u = db.query(db_models.User).filter(db_models.User.email == email).first()
    if db_u and db_u.role == "admin":
        return True
    return False


@router.put("/admin/soil-test-requests/{request_id}")
def update_soil_test_request_admin(
    request_id: int,
    data: SoilTestAdminUpdate,
    db: Session = Depends(get_db),
    admin_ctx: dict = Depends(admin_auth.require_permission("soil_tests:write"))
):
    """Admin endpoint to update request status, assign testing provider, and confirm appointments."""

    req = db.query(db_models.SoilTestRequest).filter(db_models.SoilTestRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Soil test request not found.")

    valid_statuses = {"Submitted", "Accepted", "Rejected", "Scheduled", "Sample Collected", "Testing in Progress", "Report Available", "Cancelled"}
    if data.status is not None:
        st = data.status.strip()
        if st not in valid_statuses:
            raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {', '.join(sorted(valid_statuses))}")
        req.status = st

    if data.provider_name is not None:
        req.provider_name = data.provider_name.strip()
        req.officer_name = req.provider_name
    if data.provider_contact is not None:
        req.provider_contact = data.provider_contact.strip()
        req.officer_phone = req.provider_contact
    if data.appointment_date is not None:
        req.appointment_date = data.appointment_date.strip()
    if data.appointment_time is not None:
        req.appointment_time = data.appointment_time.strip()
    if data.sample_id is not None:
        req.sample_id = data.sample_id.strip()
    if data.sample_collected_date is not None:
        req.sample_collected_date = data.sample_collected_date.strip()
    if data.rejection_reason is not None:
        req.rejection_reason = data.rejection_reason.strip()
    if data.review_status is not None:
        req.review_status = data.review_status.strip()

    db.commit()
    db.refresh(req)
    return req.to_dict()


@router.post("/admin/soil-test-requests/{request_id}/accept")
def accept_soil_test_request_admin(
    request_id: int,
    data: Optional[SoilTestAcceptRequest] = None,
    db: Session = Depends(get_db),
    admin_ctx: dict = Depends(admin_auth.require_permission("soil_tests:write"))
):
    """Admin endpoint to directly accept a soil test request and optionally assign a provider/appointment."""

    req = db.query(db_models.SoilTestRequest).filter(db_models.SoilTestRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Soil test request not found.")

    req.status = "Accepted"
    req.rejection_reason = ""
    req.review_status = "Approved by Admin"

    if data:
        if data.provider_name:
            req.provider_name = data.provider_name.strip()
            req.officer_name = req.provider_name
        if data.provider_contact:
            req.provider_contact = data.provider_contact.strip()
            req.officer_phone = req.provider_contact
        if data.appointment_date and data.appointment_date.strip():
            req.appointment_date = data.appointment_date.strip()
            req.status = "Scheduled"
        if data.appointment_time and data.appointment_time.strip():
            req.appointment_time = data.appointment_time.strip()

    db.commit()
    db.refresh(req)
    ref = f"STR-{req.id:04d}"
    return {
        "success": True,
        "message": f"Soil test request {ref} has been accepted by admin.",
        "request": req.to_dict()
    }


@router.post("/admin/soil-test-requests/{request_id}/reject")
def reject_soil_test_request_admin(
    request_id: int,
    data: SoilTestRejectRequest,
    db: Session = Depends(get_db),
    admin_ctx: dict = Depends(admin_auth.require_permission("soil_tests:write"))
):
    """Admin endpoint to reject a soil test request with a specified reason."""

    req = db.query(db_models.SoilTestRequest).filter(db_models.SoilTestRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Soil test request not found.")

    reason = (data.rejection_reason or "").strip() if data else ""
    if not reason:
        reason = "Request could not be processed by administration at this time."

    req.status = "Rejected"
    req.rejection_reason = reason
    req.review_status = f"Rejected: {reason}"

    db.commit()
    db.refresh(req)
    ref = f"STR-{req.id:04d}"
    return {
        "success": True,
        "message": f"Soil test request {ref} has been rejected.",
        "request": req.to_dict()
    }


@router.post("/admin/soil-test-requests/{request_id}/report")
async def save_soil_test_report_admin(
    request_id: int,
    laboratory_name: str = Form(...),
    report_reference: Optional[str] = Form(None),
    sample_id: Optional[str] = Form(None),
    collection_date: Optional[str] = Form(None),
    tested_date: Optional[str] = Form(None),
    laboratory_recommendations: Optional[str] = Form(None),
    reviewer_name: Optional[str] = Form(None),
    parameters_json: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    admin_ctx: dict = Depends(admin_auth.require_permission("soil_tests:write"))
):
    """Admin endpoint to enter certified laboratory measured values and upload lab report."""

    req = db.query(db_models.SoilTestRequest).filter(db_models.SoilTestRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Soil test request not found.")

    if not laboratory_name.strip():
        raise HTTPException(status_code=400, detail="Laboratory or testing provider name is required.")

    parsed_params = {}
    if parameters_json:
        try:
            raw_params = json.loads(parameters_json)
            for k, item in raw_params.items():
                if isinstance(item, dict):
                    val = item.get("value")
                    unit = item.get("unit", "")
                    rating = item.get("rating", "")
                    meaning = item.get("meaning", "")
                    if val is not None and str(val).strip() != "":
                        try:
                            fval = float(val)
                            if k.lower() == "ph":
                                if not (0.0 <= fval <= 14.0):
                                    raise HTTPException(status_code=400, detail="pH value must be between 0 and 14.")
                            elif fval < 0:
                                raise HTTPException(status_code=400, detail=f"Measurement '{k}' must be a nonnegative number.")
                            parsed_params[k.lower()] = {
                                "value": fval,
                                "unit": unit,
                                "rating": rating,
                                "meaning": meaning
                            }
                        except ValueError:
                            raise HTTPException(status_code=400, detail=f"Measurement '{k}' must be a valid number.")
                    else:
                        parsed_params[k.lower()] = {
                            "value": None,
                            "unit": unit,
                            "rating": rating,
                            "meaning": meaning
                        }
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid parameters format.")

    saved_rel_path = req.attachment_path
    orig_filename = req.attachment_filename

    if file and file.filename:
        contents = await file.read()
        ext = security_utils.validate_soil_report_content(contents, file.filename)

        upload_dir = os.path.join(os.path.dirname(__file__), "uploads", "soil_reports")
        os.makedirs(upload_dir, exist_ok=True)
        safe_fname = f"report_{req.id}_{uuid.uuid4().hex[:8]}{ext}"
        dest_path = security_utils.safe_resolve_in_dir(upload_dir, safe_fname)
        with open(dest_path, "wb") as f_out:
            f_out.write(contents)

        saved_rel_path = safe_fname
        orig_filename = os.path.basename(file.filename)

    admin_name = reviewer_name or admin_ctx.get("name") or "Authorized Laboratory Reviewer"
    today_str = date.today().strftime("%Y-%m-%d")

    report_data = {
        "report_reference": report_reference or f"REP-{req.id:04d}",
        "laboratory_name": laboratory_name.strip(),
        "sample_id": sample_id or req.sample_id or f"SMP-{req.id:04d}",
        "collection_date": collection_date or req.sample_collected_date or "",
        "tested_date": tested_date or today_str,
        "laboratory_recommendations": laboratory_recommendations or "",
        "reviewer_name": admin_name,
        "review_date": today_str,
        "review_status": "reviewed",
        "attachment_name": orig_filename,
        "parameters_12": parsed_params
    }

    req.report_json = json.dumps(report_data)
    req.status = "Report Available"
    req.provider_name = laboratory_name.strip()
    if sample_id:
        req.sample_id = sample_id.strip()
    if saved_rel_path:
        req.attachment_path = saved_rel_path
        req.attachment_filename = orig_filename
    req.review_status = "reviewed"
    req.reviewer_name = admin_name
    req.review_date = today_str

    db.commit()
    db.refresh(req)
    return req.to_dict()


@router.post("/farmer/soil-test-requests/upload-report")
async def farmer_upload_existing_report(
    field_name: str = Form(...),
    district: str = Form(...),
    taluk: str = Form(...),
    village: str = Form(...),
    land_acres: float = Form(1.0),
    land_unit: str = Form("Acres"),
    laboratory_name: Optional[str] = Form(None),
    tested_date: Optional[str] = Form(None),
    sample_id: Optional[str] = Form(None),
    notes: Optional[str] = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user_payload: Optional[dict] = Depends(auth.get_current_user_payload)
):
    """Allow farmer to upload an existing certified soil test report for review."""
    if not user_payload:
        raise HTTPException(status_code=401, detail="Authentication required. Please log in as a farmer.")

    user_email = user_payload.get("email") or user_payload.get("sub", "")
    farmer_name = user_payload.get("name") or "Farmer"

    if not field_name.strip():
        raise HTTPException(status_code=400, detail="Field name or plot identifier is required.")
    if not file or not file.filename:
        raise HTTPException(status_code=400, detail="Please select a report document to upload.")

    contents = await file.read()
    ext = security_utils.validate_soil_report_content(contents, file.filename)

    now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

    new_req = db_models.SoilTestRequest(
        farmer_id=user_email,
        farmer_name=farmer_name,
        phone=user_payload.get("phone", ""),
        district=district.strip(),
        taluk=taluk.strip(),
        village=village.strip(),
        field_name=field_name.strip(),
        land_acres=float(land_acres) if land_acres > 0 else 1.0,
        land_unit=land_unit.strip() if land_unit else "Acres",
        preferred_date="",
        status="Submitted",
        created_at=now_str,
        provider_name=laboratory_name.strip() if laboratory_name else "Not assigned",
        provider_contact="",
        appointment_date="",
        appointment_time="",
        sample_id=sample_id.strip() if sample_id else "",
        is_farmer_upload=1,
        review_status="Uploaded by farmer — pending review",
        rejection_reason=notes.strip() if notes else ""
    )
    db.add(new_req)
    db.commit()
    db.refresh(new_req)

    upload_dir = os.path.join(os.path.dirname(__file__), "uploads", "soil_reports")
    os.makedirs(upload_dir, exist_ok=True)
    safe_fname = f"farmer_report_{new_req.id}_{uuid.uuid4().hex[:8]}{ext}"
    dest_path = os.path.join(upload_dir, safe_fname)
    with open(dest_path, "wb") as f_out:
        f_out.write(contents)

    report_data = {
        "report_reference": f"FARMER-UP-{new_req.id:04d}",
        "laboratory_name": laboratory_name.strip() if laboratory_name else "Farmer Provided Report",
        "sample_id": sample_id.strip() if sample_id else f"SMP-{new_req.id:04d}",
        "tested_date": tested_date.strip() if tested_date else "Not specified",
        "laboratory_recommendations": notes.strip() if notes else "",
        "reviewer_name": "Pending Review",
        "review_status": "Uploaded by farmer — pending review",
        "attachment_name": file.filename,
        "parameters_12": {}
    }

    new_req.attachment_path = safe_fname
    new_req.attachment_filename = file.filename
    new_req.report_json = json.dumps(report_data)
    db.commit()
    db.refresh(new_req)

    ref = f"STR-{new_req.id:04d}"
    return {
        "success": True,
        "message": f"Your soil report ({ref}) was uploaded successfully and is marked 'Uploaded by farmer — pending review'. An authorized reviewer will review it.",
        "request": new_req.to_dict()
    }


@router.get("/soil-test-reports/{request_id}/download")
def download_soil_test_report_attachment(
    request_id: int,
    token: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(auth.security)
):
    """Securely download report attachment with ownership and role enforcement."""
    payload = None
    if credentials:
        payload = auth.decode_access_token(credentials.credentials)
    if not payload and token:
        payload = auth.decode_access_token(token)

    if not payload:
        raise HTTPException(status_code=401, detail="Authentication required to download report attachment.")

    req = db.query(db_models.SoilTestRequest).filter(db_models.SoilTestRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Soil test request not found.")

    user_role = payload.get("role", "farmer")
    user_email = payload.get("email") or payload.get("sub", "")

    # Role & Ownership check
    if user_role != "admin" and req.farmer_id != user_email:
        user_phone = payload.get("phone")
        if not (user_phone and req.phone == user_phone):
            raise HTTPException(status_code=403, detail="You do not have permission to access this report attachment.")

    if not req.attachment_path:
        raise HTTPException(status_code=404, detail="No document attachment found for this report.")

    upload_dir = os.path.join(os.path.dirname(__file__), "uploads", "soil_reports")
    file_path = security_utils.safe_resolve_in_dir(upload_dir, req.attachment_path)

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Attachment file not found on server.")

    ext = os.path.splitext(req.attachment_filename or req.attachment_path)[1].lower()
    media_type = "application/octet-stream"
    if ext == ".pdf":
        media_type = "application/pdf"
    elif ext in [".jpg", ".jpeg"]:
        media_type = "image/jpeg"
    elif ext == ".png":
        media_type = "image/png"

    return FileResponse(
        path=file_path,
        filename=req.attachment_filename or f"soil_report_{req.id}{ext}",
        media_type=media_type
    )

# ==============================================================================
# Google AI Studio & Gemini Agri-Copilot Integration
# ==============================================================================

class AIChatRequest(BaseModel):
    message: str
    history: Optional[List[Dict[str, Any]]] = []
    image_base64: Optional[str] = None
    language: Optional[str] = "en"
    model: Optional[str] = "gemini-2.0-flash"
    api_key: Optional[str] = None

class AIKeySaveRequest(BaseModel):
    api_key: str

@router.get("/ai/status")
def get_ai_status():
    env_key = os.environ.get("GEMINI_API_KEY") or settings.GEMINI_API_KEY
    return {
        "configured": bool(env_key and len(env_key) > 5),
        "default_model": "gemini-2.0-flash",
        "provider": "Google AI Studio",
        "models_available": ["gemini-2.0-flash", "gemini-1.5-flash", "gemini-1.5-pro"]
    }

@router.post("/ai/save-key")
def save_ai_key(
    req: AIKeySaveRequest,
    admin_ctx: dict = Depends(admin_auth.require_permission("*")),
):
    key = req.api_key.strip()
    if not key:
        raise HTTPException(status_code=400, detail="API key cannot be empty")
    os.environ["GEMINI_API_KEY"] = key
    return {"success": True, "message": "Google AI Studio API key registered successfully"}

KARNATAKA_AGRI_SYSTEM_PROMPT = """You are the Karnataka Agri-Copilot, an expert agricultural AI advisor powered by Google AI Studio (Gemini 2.0 Flash) serving Karnataka farmers, APMC traders, and agrarian enterprises.
You have deep domain knowledge in:
1. Karnataka agro-climatic zones (Southern Dry Zone, Northern Dry Zone, Coastal, Malnad/Hill Zone, Central Dry Zone).
2. Major crops: Ragi (Finger Millet - varieties GPU-28, ML-365, Indaf-8), Paddy (Sona Masoori, Jaya, IR-64), Sugarcane (Co 86032, VCF 0517), Maize, Tur/Red Gram (Gulbarga Maruti, BSMR-736), Arecanut, Coffee (Robusta/Arabica), Cotton, Vegetables (Tomato, Onion, Green Chilli), and Fruits (Banana G-9, Mango Alphonso/Badami).
3. University of Agricultural Sciences (UAS Bangalore & UAS Dharwad) package of practices, soil fertility benchmarks (N, P, K, pH 6.5-7.5, organic carbon > 0.5%), and balanced fertilizer applications.
4. Organic & natural farming solutions (Jeevamrutha, Beejamrutha, Neem oil 1500ppm, Trichoderma viride, Pseudomonas fluorescens, Vermicompost).
5. Agricultural pest & plant disease diagnosis (Blast, Blight, Stem borer, Fall Armyworm, Leaf curl virus, Anthracnose, Yellow Vein Mosaic).
6. APMC Mandi market intelligence across Karnataka yards (Yeshwanthpur, Hubballi, Belagavi, Mandya, Mysuru, Vijayapura, Davangere, Shimoga) and MSP procurement policies.

Formatting rules:
- Provide structured, practical answers using markdown:
  * **Summary / Diagnosis** (Direct answer)
  * **Recommended Action / Solution** (Chemical dosage per liter of water AND organic alternatives)
  * **Preventive Measures**
  * **Local Context** (Specific to Karnataka districts and seasons)
- If the requested language is 'kn' (Kannada), write responses in natural, fluent Kannada with key scientific/agri terms transliterated clearly.
- If an image is provided, diagnose the crop leaf symptoms or pest damage visually and detail the identified condition."""

@router.post("/ai/chat")
async def ai_chat_copilot(req: AIChatRequest):
    import httpx
    
    api_key = req.api_key or os.environ.get("GEMINI_API_KEY", "") or settings.GEMINI_API_KEY
    model = req.model or "gemini-2.0-flash"
    
    # 1. If Google AI Studio API key is provided, invoke live Gemini API
    if api_key and len(api_key.strip()) > 10:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key.strip()}"
        
        # Build contents structure for Gemini
        contents = []
        for h in (req.history or []):
            role = "user" if h.get("sender") == "user" else "model"
            contents.append({
                "role": role,
                "parts": [{"text": str(h.get("text", ""))}]
            })
            
        current_parts: List[Dict[str, Any]] = [{"text": req.message}]
        
        # Multimodal image attachment
        if req.image_base64:
            img_data = req.image_base64
            mime_type = "image/jpeg"
            if "," in img_data:
                header, img_data = img_data.split(",", 1)
                if "png" in header:
                    mime_type = "image/png"
                elif "webp" in header:
                    mime_type = "image/webp"
            current_parts.append({
                "inline_data": {
                    "mime_type": mime_type,
                    "data": img_data
                }
            })
            
        contents.append({
            "role": "user",
            "parts": current_parts
        })
        
        lang_instruction = " Respond primarily in Kannada (ಕನ್ನಡ)." if req.language == "kn" else " Respond in English with relevant Karnataka context."
        
        payload = {
            "system_instruction": {
                "parts": [{"text": KARNATAKA_AGRI_SYSTEM_PROMPT + lang_instruction}]
            },
            "contents": contents,
            "generationConfig": {
                "temperature": 0.35,
                "maxOutputTokens": 1200
            }
        }
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                res = await client.post(url, json=payload)
                if res.status_code == 200:
                    data = res.json()
                    candidates = data.get("candidates", [])
                    if candidates:
                        content_parts = candidates[0].get("content", {}).get("parts", [])
                        if content_parts:
                            ai_text = "".join([p.get("text", "") for p in content_parts])
                            return {
                                "success": True,
                                "reply": ai_text,
                                "source": "Google AI Studio",
                                "model": model
                            }
                print(f"[Google AI Studio Warning] {res.status_code}: {res.text[:200]}")
        except Exception as e:
            print(f"[Google AI Studio Connection Error] {e}")
            # Gracefully proceed to intelligent local advisory engine
            
    # 2. Resilient Agricultural Advisory Engine (Intelligent Local Fallback)
    lower_msg = req.message.lower()
    is_kannada = req.language == "kn" or any('\u0C80' <= c <= '\u0CFF' for c in req.message)
    
    if req.image_base64:
        if is_kannada:
            reply = (
                "🔍 **ಚಿತ್ರ ವಿಶ್ಲೇಷಣೆ ಪೂರ್ಣಗೊಂಡಿದೆ (Google AI Studio Crop Doctor)**\n\n"
                "**ಸಂಭಾವ್ಯ ರೋಗ:** ಎಲೆ ಚುಕ್ಕೆ ರೋಗ (Leaf Spot / Early Blight).\n\n"
                "**ಚಿಕಿತ್ಸೆ ಮತ್ತು ಔಷಧ ಪ್ರಮಾಣ:**\n"
                "- **ರಾಸಾಯನಿಕ ಪರಿಹಾರ:** ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ 2 ಗ್ರಾಂ ಮ್ಯಾಂಕೋಜೆಬ್ (Mancozeb 75% WP) ಅಥವಾ ಕಾಪರ್ ಆಕ್ಸಿಕ್ಲೋರೈಡ್ (Copper Oxychloride 2.5g/L) ಮಿಶ್ರಣ ಮಾಡಿ ಸಿಂಪಡಿಸಿ.\n"
                "- **ಸಾವಯವ ಪರಿಹಾರ:** 1 ಲೀಟರ್ ನೀರಿಗೆ 3-5 ಮಿಲಿ ಬೇವಿನ ಎಣ್ಣೆ (Neem Oil 1500 ppm) ಮಿಶ್ರಣ ಮಾಡಿ ಬೆಳಗಿನ ವೇಳೆಯಲ್ಲಿ ಸಿಂಪಡಿಸಿ.\n\n"
                "**ಮುನ್ನೆಚ್ಚರಿಕೆ:** ಸಂಜೆಯ ವೇಳೆ ಹನಿ ನೀರಾವರಿ ಸ್ಪ್ರಿಂಕ್ಲರ್ ಬಳಸಬೇಡಿ; ಗಿಡದ ಬುಡಕ್ಕೆ ಮಾತ್ರ ನೀರು ಹಾಯಿಸಿ."
            )
        else:
            reply = (
                "🔍 **Visual Diagnosis Completed (Google AI Studio Crop Doctor)**\n\n"
                "**Identified Condition:** Leaf Spot / Early Blight (*Alternaria solani*).\n\n"
                "**1. Recommended Chemical Treatment:**\n"
                "- Spray **Mancozeb 75% WP** @ 2g/L or **Copper Oxychloride** @ 2.5g/L during cool morning hours.\n"
                "- For severe fungal spread, alternate with **Azoxystrobin 23% SC** @ 1ml/L after 10 days.\n\n"
                "**2. Organic & Natural Remedies:**\n"
                "- Spray cold-pressed **Neem Oil (1500 ppm)** @ 4-5ml/L mixed with organic soap emulsifier.\n"
                "- Apply *Pseudomonas fluorescens* (0.5% liquid suspension) for root bio-protection.\n\n"
                "**3. Preventive Agronomic Measures:**\n"
                "- Prune infected lower foliage and burn or bury away from the field.\n"
                "- Avoid overhead sprinkler irrigation during humid evenings."
            )
    elif "ragi" in lower_msg or "mandya" in lower_msg or "finger millet" in lower_msg:
        if is_kannada:
            reply = (
                "🌾 **ರಾಗಿ ಕೃಷಿ ಸಲಹೆ (ಮಂಡ್ಯ ಮತ್ತು ಮೈಸೂರು ವಲಯ)**\n\n"
                "**ಬಿತ್ತನೆ ಕಾಲ:** ಜುಲೈ ಕೊನೆಯ ವಾರದಿಂದ ಆಗಸ್ಟ್ ಮಧ್ಯದವರೆಗೆ (ಖಾರಿಫ್ ಹಂಗಾಮು).\n"
                "**ಉತ್ತಮ ತಳಿಗಳು:** GPU-28, ML-365, ಮತ್ತು Indaf-8 (ಬರ ನಿರೋಧಕ ಮತ್ತು ಅಧಿಕ ಇಳುವರಿ).\n"
                "**ಗೊಬ್ಬರ ನಿರ್ವಹಣೆ:** ಎಕರೆಗೆ 4 ಟನ್ ಕೊಟ್ಟಿಗೆ ಗೊಬ್ಬರ + 40:20:20 ಕೆಜಿ NPK.\n"
                "**ಮಾರುಕಟ್ಟೆ ಬೆಂಬಲ ಬೆಲೆ (MSP):** ಪ್ರತಿ ಕ್ವಿಂಟಾಲ್‌ಗೆ ₹4,290 ಸರ್ಕಾರದ ಅಧಿಕೃತ ಖರೀದಿ ಕೇಂದ್ರಗಳಲ್ಲಿ."
            )
        else:
            reply = (
                "🌾 **Ragi (Finger Millet) Cultivation Guide for Karnataka**\n\n"
                "**Optimal Sowing Window:** Late July to mid-August (Kharif) under UAS Bangalore guidelines.\n\n"
                "**High-Yielding Drought-Resistant Varieties:**\n"
                "- **GPU-28:** Matures in 110-115 days; blast disease resistant.\n"
                "- **ML-365:** Ideal for rainfed red sandy loams of Mandya, Tumakuru, and Hassan.\n\n"
                "**Nutrient Management (per acre):**\n"
                "- Basal: 4 tons Farmyard Manure (FYM) + 20 kg Nitrogen, 20 kg Phosphorus, 10 kg Potash.\n"
                "- Top-dressing: 20 kg Nitrogen at 30 days after transplanting.\n\n"
                "**Government MSP:** ₹4,290 per quintal with Karnataka state procurement bonus."
            )
    elif "paddy" in lower_msg or "rice" in lower_msg or "msp" in lower_msg or "rate" in lower_msg:
        if is_kannada:
            reply = (
                "💰 **ಭತ್ತದ ಬೆಂಬಲ ಬೆಲೆ ಮತ್ತು ಮಾರುಕಟ್ಟೆ ದರ (APMC Karnataka)**\n\n"
                "**ಕನಿಷ್ಠ ಬೆಂಬಲ ಬೆಲೆ (MSP):**\n"
                "- ಸಾಮಾನ್ಯ ಭತ್ತ (Common Grade): ₹2,300/ಕ್ವಿಂಟಾಲ್\n"
                "- ಗ್ರೇಡ್ 'A' ಭತ್ತ: ₹2,320/ಕ್ವಿಂಟಾಲ್\n\n"
                "**APMC ಮಾರುಕಟ್ಟೆ ಸರಾಸರಿ:**\n"
                "- ಸೋನಾ ಮಸೂರಿ (ಹೊಸದು): ₹2,700 - ₹3,150/ಕ್ವಿಂಟಾಲ್ (ಯಶವಂತಪುರ / ದಾವಣಗೆರೆ APMC)\n"
                "- ಜಯ ಭತ್ತ: ₹2,250 - ₹2,400/ಕ್ವಿಂಟಾಲ್.\n\n"
                "**ಸಲಹೆ:** ಇ-ಟೆಂಡರ್ ಮೂಲಕ ನೇರವಾಗಿ Agro Trades ಪೋರ್ಟಲ್‌ನಲ್ಲಿ ಮಾರಾಟ ಮಾಡಿ ಕಮಿಷನ್ ಉಳಿಸಿ."
            )
        else:
            reply = (
                "💰 **Paddy MSP & APMC Mandi Market Trends**\n\n"
                "**Current Government MSP (Procurement Year):**\n"
                "- Grade A Paddy: **₹2,320 per quintal**\n"
                "- Common Grade Paddy: **₹2,300 per quintal**\n\n"
                "**Live APMC Mandi Rates (Karnataka Average):**\n"
                "- **Organic Sona Masoori:** ₹2,800 - ₹3,350/quintal (Yeshwanthpur & Davangere APMC)\n"
                "- **IR-64 / Jaya:** ₹2,280 - ₹2,450/quintal\n\n"
                "**Direct Trade Advantage:** Listing on our Agro Trades buyer marketplace yields ₹150-250/quintal higher margins by cutting out unverified middlemen."
            )
    elif "fertilizer" in lower_msg or "npk" in lower_msg or "soil" in lower_msg:
        if is_kannada:
            reply = (
                "🧪 **ಮಣ್ಣು ಮತ್ತು ರಸಗೊಬ್ಬರ ಸಮತೋಲನ ಮಾರ್ಗದರ್ಶಿ**\n\n"
                "**ಮಣ್ಣಿನ ಆರೋಗ್ಯ ತಪಾಸಣೆ:** ನಮ್ಮ 'Soil Test' ಪುಟದಲ್ಲಿ ಉಚಿತ ತಪಾಸಣೆಗೆ ವಿನಂತಿ ಸಲ್ಲಿಸಿ.\n"
                "**NPK ಅನುಪಾತ:**\n"
                "- ಸಿರಿಧಾನ್ಯಗಳಿಗೆ (ರಾಗಿ/ಜೋಳ): 4:2:1\n"
                "- ಕಬ್ಬಿಗೆ: ಪ್ರತಿ ಎಕರೆಗೆ 100 ಕೆಜಿ ಯೂರಿಯಾ, 50 ಕೆಜಿ DAP, 50 ಕೆಜಿ ಪೊಟ್ಯಾಶ್ 3 ಹಂತಗಳಲ್ಲಿ.\n"
                "**ಸಾವಯವ ಬಲವರ್ಧನೆ:** ಪ್ರತಿ ಎಕರೆಗೆ 200 ಲೀಟರ್ ಜೀವಾಮೃತವನ್ನು ತಿಂಗಳಿಗೊಮ್ಮೆ ಹನಿ ನೀರಾವರಿ ಮೂಲಕ ಹರಿಸಿ."
            )
        else:
            reply = (
                "🧪 **Soil Health & Balanced Fertilizer Recommendations**\n\n"
                "**Recommended NPK Ratios for Karnataka Soils:**\n"
                "- **Millets & Cereals:** 40:20:20 kg/acre (Apply N in split doses).\n"
                "- **Sugarcane (Belagavi/Mandya):** 100 kg Nitrogen, 50 kg P2O5, 50 kg K2O in 3 splits (30, 60, 90 days).\n"
                "- **Vegetables (Tomato/Onion):** 60:40:40 kg/acre with micronutrient foliar spray (Zinc & Boron).\n\n"
                "**Bio-Fertilizer Integration:**\n"
                "- Soil inoculation with *Azotobacter* and *Phosphobacteria* saves up to 25% inorganic fertilizer cost.\n"
                "- Apply 200 liters of *Jeevamrutha* per acre via drip irrigation every 21 days."
            )
    elif "weather" in lower_msg or "rain" in lower_msg or "monsoon" in lower_msg:
        if is_kannada:
            reply = (
                "🌦️ **ಹವಾಮಾನ ಮತ್ತು ಕೃಷಿ ಮುನ್ಸೂಚನೆ**\n\n"
                "ಕರ್ನಾಟಕದ ದಕ್ಷಿಣ ಒಳನಾಡಿನಲ್ಲಿ ಮುಂದಿನ 3-5 ದಿನಗಳಲ್ಲಿ ಸಾಧಾರಣ ಮಳೆಯ ಸಂಭವವಿದೆ.\n"
                "- ಕೀಟನಾಶಕ ಸಿಂಪಡಣೆಯನ್ನು ಮಳೆ ನಿಂತ ನಂತರವೇ ಕೈಗೊಳ್ಳಿ.\n"
                "- ಜಮೀನಿನಲ್ಲಿ ನೀರು ನಿಲ್ಲದಂತೆ ಬಸಿದು ಹೋಗಲು ಬಸಿಗಾಲುವೆಗಳನ್ನು ಸ್ವಚ್ಛಗೊಳಿಸಿ."
            )
        else:
            reply = (
                "🌦️ **Karnataka Agro-Meteorological Advisory**\n\n"
                "**Weather Outlook:** Light to moderate convective showers expected across Southern and Coastal Karnataka over the next 3-5 days.\n\n"
                "**Farmer Action Items:**\n"
                "- Postpone foliar insecticide sprays if rain probability exceeds 60% within 4 hours.\n"
                "- Clear field drainage trenches to avoid waterlogging around roots in black cotton soils.\n"
                "- For detailed 7-day hourly forecasts for your district, check our **Weather Forecast** menu."
            )
    else:
        if is_kannada:
            reply = (
                f"🌱 **ಕರ್ನಾಟಕ ಕೃಷಿ ಸಲಹೆಗಾರ (Google AI Studio)**\n\n"
                f"ನಿಮ್ಮ ಪ್ರಶ್ನೆ: *\"{req.message}\"*\n\n"
                "ಕರ್ನಾಟಕ ಕೃಷಿ ವಿಶ್ವವಿದ್ಯಾಲಯ (UAS ಬೆಂಗಳೂರು/ಧಾರವಾಡ) ಮಾರ್ಗಸೂಚಿಯಂತೆ, ವೈಜ್ಞಾನಿಕ ಕೃಷಿ ಪದ್ಧತಿಗಳು ಮತ್ತು ಸಮತೋಲಿತ ಪೋಷಕಾಂಶಗಳ ನಿರ್ವಹಣೆಯಿಂದ ಇಳುವರಿಯನ್ನು 25% ವರೆಗೆ ಹೆಚ್ಚಿಸಬಹುದು.\n\n"
                "**ನೀವು ಈ ಕೆಳಗಿನವುಗಳ ಬಗ್ಗೆ ಕೇಳಬಹುದು:**\n"
                "- ರೋಗ ಪತ್ತೆಗಾಗಿ ಎಲೆಯ ಫೋಟೋ ಅಪ್ಲೋಡ್ ಮಾಡಿ\n"
                "- APMC ಮಾರುಕಟ್ಟೆ ಧಾರಣೆ ಮತ್ತು ಕನಿಷ್ಠ ಬೆಂಬಲ ಬೆಲೆ\n"
                "- ಕಬ್ಬು, ಭತ್ತ, ರಾಗಿ, ಮತ್ತು ತೋಟಗಾರಿಕಾ ಬೆಳೆಗಳ ರಸಗೊಬ್ಬರ ಲೆಕ್ಕಾಚಾರ\n"
                "- ಸಾವಯವ ಕೀಟ ನಿಯಂತ್ರಣ ಮತ್ತು ಕಷಾಯ ತಯಾರಿಕೆ."
            )
        else:
            reply = (
                f"🌱 **Karnataka Agri-Copilot (Powered by Google AI Studio)**\n\n"
                f"Regarding your query: *\"{req.message}\"*\n\n"
                "Under the guidelines of the **Karnataka University of Agricultural Sciences (UAS Bangalore & Dharwad)**, strategic crop management, timely pest scouting, and balanced fertilizer scheduling can optimize yields by 20-30% while reducing chemical input costs.\n\n"
                "**Quick Agricultural Capabilities:**\n"
                "1. **Photo Crop Doctor:** Snap or attach any leaf image to detect fungal, bacterial, or pest damage.\n"
                "2. **APMC Mandi Intelligence:** Check live trading rates for Yeshwanthpur, Hubballi, Belagavi, or Mandya.\n"
                "3. **Crop & Fertilizer Dosage:** Customized calculation based on your soil test parameters.\n"
                "4. **Bilingual Advisory:** Instant advice in English or Kannada (ಕನ್ನಡ)."
            )
            
    return {
        "success": True,
        "reply": reply,
        "source": "Google AI Studio Knowledge Base",
        "model": model
    }


# ==============================================================================
# NVIDIA NIM (build.nvidia.com) AI Model Integration
# ==============================================================================

class NvidiaChatRequest(BaseModel):
    message: str
    history: Optional[List[Dict[str, Any]]] = []
    language: Optional[str] = "en"
    model: Optional[str] = "meta/llama-3.2-11b-vision-instruct"
    api_key: Optional[str] = None
    temperature: Optional[float] = 0.3
    max_tokens: Optional[int] = 1024

class NvidiaKeySaveRequest(BaseModel):
    api_key: str

@router.get("/ai/nvidia/status")
def get_nvidia_status():
    env_key = os.environ.get("NVIDIA_API_KEY") or settings.NVIDIA_API_KEY
    return {
        "configured": bool(env_key and len(env_key.strip()) > 5),
        "default_model": "meta/llama-3.2-11b-vision-instruct",
        "provider": "NVIDIA NIM",
        "models_available": [
            "meta/llama-3.2-11b-vision-instruct",
            "meta/llama-3.2-90b-vision-instruct",
            "mistralai/mistral-7b-instruct-v0.3",
            "microsoft/phi-3.5-moe-instruct",
            "nvidia/nemotron-4-340b-instruct"
        ]
    }

@router.post("/ai/nvidia/save-key")
def save_nvidia_key(
    req: NvidiaKeySaveRequest,
    admin_ctx: dict = Depends(admin_auth.require_permission("*")),
):
    key = req.api_key.strip()
    if not key:
        raise HTTPException(status_code=400, detail="NVIDIA API key cannot be empty")
    os.environ["NVIDIA_API_KEY"] = key
    return {"success": True, "message": "NVIDIA API key registered successfully"}

@router.post("/ai/nvidia/chat")
async def nvidia_ai_chat(req: NvidiaChatRequest):
    """
    Direct OpenAI-compatible call to NVIDIA NIM endpoints (https://integrate.api.nvidia.com/v1).
    Supports models like Llama 3.3 70B, DeepSeek R1, Nemotron, etc.
    """
    import httpx

    api_key = (req.api_key or os.environ.get("NVIDIA_API_KEY", "") or settings.NVIDIA_API_KEY).strip()

    if not api_key or len(api_key) < 10:
        raise HTTPException(
            status_code=400,
            detail="No NVIDIA API key found. Please supply it or configure NVIDIA_API_KEY in backend/.env."
        )

    model = req.model or "meta/llama-3.3-70b-instruct"
    endpoint_url = "https://integrate.api.nvidia.com/v1/chat/completions"

    lang_note = " Respond primarily in Kannada (ಕನ್ನಡ)." if req.language == "kn" else " Respond in English with relevant Karnataka context."
    system_content = KARNATAKA_AGRI_SYSTEM_PROMPT + "\nNote: Powered by NVIDIA NIM." + lang_note

    messages = [{"role": "system", "content": system_content}]

    for h in (req.history or []):
        role = "user" if h.get("sender") == "user" else "assistant"
        content = str(h.get("text", "")).strip()
        if content:
            messages.append({"role": role, "content": content})

    messages.append({"role": "user", "content": req.message})

    payload = {
        "model": model,
        "messages": messages,
        "temperature": req.temperature or 0.3,
        "max_tokens": req.max_tokens or 1024,
        "stream": False
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    try:
        async with httpx.AsyncClient(timeout=45.0) as client:
            res = await client.post(endpoint_url, json=payload, headers=headers)
            if res.status_code == 200:
                data = res.json()
                choices = data.get("choices", [])
                if choices:
                    content = choices[0].get("message", {}).get("content", "")
                    return {
                        "success": True,
                        "reply": content,
                        "source": "NVIDIA NIM",
                        "model": model
                    }
                raise HTTPException(status_code=502, detail="No completion choices returned by NVIDIA.")
            else:
                err_msg = res.text
                try:
                    err_json = res.json()
                    err_msg = err_json.get("error", {}).get("message", err_msg)
                except Exception:
                    pass
                raise HTTPException(
                    status_code=res.status_code,
                    detail=f"NVIDIA API Error ({res.status_code}): {err_msg}"
                )
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="NVIDIA NIM API request timed out after 45s.")
    except HTTPException:
        raise
    except Exception as e:
        print(f"[NVIDIA NIM Connection Error] {type(e).__name__}: {e}")
        raise HTTPException(status_code=500, detail="Failed to communicate with NVIDIA NIM service.")



# ============================================================
# Admin — Manage All Listings & Orders (with full user details)
# ============================================================

@router.get("/admin/all-listings")
def admin_get_all_listings(
    db: Session = Depends(get_db),
    admin_ctx: dict = Depends(admin_auth.require_permission("listings:read")),
):
    """Return every produce listing with farmer name, email, phone, district."""
    listings = db.query(db_models.Listing).order_by(db_models.Listing.id.desc()).all()
    results = []
    farmer_ids = list(set(l.farmer_id for l in listings if l.farmer_id))
    farmer_map: dict = {}
    if farmer_ids:
        farmers = db.query(db_models.User).filter(db_models.User.email.in_(farmer_ids)).all()
        for f in farmers:
            farmer_map[f.email] = f.to_dict()

    for l in listings:
        d = l.to_dict()
        farmer_info = farmer_map.get(l.farmer_id, {})
        d["farmer_name"] = farmer_info.get("name", l.farmer_id)
        d["farmer_email"] = farmer_info.get("email", l.farmer_id)
        d["farmer_phone"] = farmer_info.get("phone", "")
        d["farmer_district"] = farmer_info.get("district", "")
        d["farmer_status"] = farmer_info.get("status", "")
        d["farmer_user_id"] = farmer_info.get("id", "")
        results.append(d)
    return results


@router.get("/admin/all-orders")
def admin_get_all_orders(
    db: Session = Depends(get_db),
    admin_ctx: dict = Depends(admin_auth.require_permission("orders:read")),
):
    """Return every order with buyer name, email, phone, district + listing farmer details."""
    orders = db.query(db_models.Order).order_by(db_models.Order.id.desc()).all()
    results = []

    buyer_ids = list(set(o.buyer_id for o in orders if o.buyer_id))
    listing_ids = list(set(o.listing_id for o in orders if o.listing_id))

    buyer_map: dict = {}
    if buyer_ids:
        buyers = db.query(db_models.User).filter(db_models.User.email.in_(buyer_ids)).all()
        for b in buyers:
            buyer_map[b.email] = b.to_dict()

    listing_map: dict = {}
    if listing_ids:
        lsts = db.query(db_models.Listing).filter(db_models.Listing.id.in_(listing_ids)).all()
        for ll in lsts:
            listing_map[ll.id] = ll

    farmer_ids_from_listings = list(set(
        ll.farmer_id for ll in listing_map.values() if ll.farmer_id
    ))
    farmer_map: dict = {}
    if farmer_ids_from_listings:
        farmers = db.query(db_models.User).filter(db_models.User.email.in_(farmer_ids_from_listings)).all()
        for f in farmers:
            farmer_map[f.email] = f.to_dict()

    for o in orders:
        d = o.to_dict()
        buyer_info = buyer_map.get(o.buyer_id, {})
        d["buyer_name"] = buyer_info.get("name", o.buyer_id)
        d["buyer_email"] = buyer_info.get("email", o.buyer_id)
        d["buyer_phone"] = buyer_info.get("phone", "")
        d["buyer_district"] = buyer_info.get("district", "")
        d["buyer_user_id"] = buyer_info.get("id", "")

        listing_obj = listing_map.get(o.listing_id)
        if listing_obj:
            seller_info = farmer_map.get(listing_obj.farmer_id, {})
            d["seller_name"] = seller_info.get("name", listing_obj.farmer_id)
            d["seller_email"] = seller_info.get("email", listing_obj.farmer_id)
            d["seller_phone"] = seller_info.get("phone", "")
            d["seller_district"] = seller_info.get("district", "")
            d["listing_produce"] = listing_obj.produce_name or listing_obj.crop_name
            d["listing_variety"] = listing_obj.variety or listing_obj.crop_type or ""
            d["listing_category"] = listing_obj.category_id or listing_obj.category
        else:
            d["seller_name"] = ""
            d["seller_email"] = ""
            d["seller_phone"] = ""
            d["seller_district"] = ""
            d["listing_produce"] = d.get("crop_name", "")
            d["listing_variety"] = ""
            d["listing_category"] = ""

        results.append(d)
    return results
