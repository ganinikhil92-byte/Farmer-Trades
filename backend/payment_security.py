"""
Farmer Trades — Razorpay Payment Verification & Idempotency Guards.
Enforces cryptographic signature checks, authoritative INR amount/currency verification,
and duplicate payment prevention without modifying the database schema.
"""

import hashlib
import hmac
import os
import threading
from contextlib import contextmanager
from typing import Any, Dict, Optional, Set

from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

import db_models
from config import settings


_inflight_lock = threading.Lock()
_inflight_payment_ids: Set[str] = set()
_order_intents_lock = threading.Lock()
_order_intents: Dict[str, Dict[str, Any]] = {}
_MAX_INTENTS = 5000


def register_order_intent(
    razorpay_order_id: str,
    buyer_email: str,
    cart_digest: str = "",
    expected_amount_inr: Optional[float] = None,
) -> None:
    """Binds a newly created Razorpay order ID to its owning buyer and cart digest."""
    oid = (razorpay_order_id or "").strip()
    email = (buyer_email or "").strip().lower()
    if not oid or not email:
        return
    with _order_intents_lock:
        if len(_order_intents) >= _MAX_INTENTS:
            oldest_key = next(iter(_order_intents), None)
            if oldest_key is not None:
                _order_intents.pop(oldest_key, None)
        _order_intents[oid] = {
            "buyer_email": email,
            "cart_digest": (cart_digest or "").strip(),
            "expected_amount_inr": expected_amount_inr,
        }


def verify_order_intent(
    razorpay_order_id: str,
    expected_buyer_email: str = "",
    expected_cart_digest: str = "",
) -> None:
    """Enforces stored buyer and cart ownership if this worker recorded the Razorpay order."""
    oid = (razorpay_order_id or "").strip()
    if not oid:
        return
    with _order_intents_lock:
        intent = _order_intents.get(oid)
    if not intent:
        return
    clean_buyer = (expected_buyer_email or "").strip().lower()
    if clean_buyer and intent.get("buyer_email") and intent["buyer_email"] != clean_buyer:
        raise HTTPException(
            status_code=403,
            detail="Payment order belongs to another buyer.",
        )
    clean_digest = (expected_cart_digest or "").strip()
    if intent.get("cart_digest") and clean_digest and intent["cart_digest"] != clean_digest:
        raise HTTPException(
            status_code=400,
            detail="Payment was authorized for a different cart.",
        )


@contextmanager
def payment_processing_lock(payment_id: str):
    """Prevents concurrent duplicate processing of the same payment ID."""
    clean_id = (payment_id or "").strip()
    if not clean_id:
        yield
        return
    with _inflight_lock:
        if clean_id in _inflight_payment_ids:
            raise HTTPException(
                status_code=409,
                detail="Payment is already being processed. Please wait and do not retry.",
            )
        _inflight_payment_ids.add(clean_id)
    try:
        yield
    finally:
        with _inflight_lock:
            _inflight_payment_ids.discard(clean_id)


def is_demo_payment_marker(value: str) -> bool:
    """Detects dev/offline simulation markers that are strictly banned outside development."""
    v = (value or "").strip().lower()
    if not v:
        return False
    return (
        v.startswith("order_demo_")
        or v.startswith("sub_order_demo_")
        or v.startswith("pay_sim_")
        or v.startswith("pay_sub_sim_")
        or "offline_dev" in v
    )


def ensure_payment_not_duplicate(
    db: Session,
    payment_id: str = "",
    razorpay_payment_id: str = "",
) -> None:
    """Rejects already-processed Razorpay or order payment IDs across all transactional tables."""
    candidates = {p.strip() for p in (payment_id, razorpay_payment_id) if p and p.strip()}
    if not candidates:
        return

    for cid in candidates:
        existing_order = (
            db.query(db_models.Order)
            .filter(db_models.Order.payment_id == cid)
            .first()
        )
        if existing_order:
            raise HTTPException(
                status_code=409,
                detail="Duplicate payment detected: this payment has already been used for an order.",
            )

        existing_sub = (
            db.query(db_models.FarmerSubscription)
            .filter(
                or_(
                    db_models.FarmerSubscription.payment_id == cid,
                    db_models.FarmerSubscription.razorpay_payment_id == cid,
                )
            )
            .first()
        )
        if existing_sub:
            raise HTTPException(
                status_code=409,
                detail="Duplicate payment detected: this payment has already been used for a subscription.",
            )

        existing_soil = (
            db.query(db_models.SoilTestRequest)
            .filter(
                or_(
                    db_models.SoilTestRequest.payment_id == cid,
                    db_models.SoilTestRequest.razorpay_payment_id == cid,
                )
            )
            .first()
        )
        if existing_soil:
            raise HTTPException(
                status_code=409,
                detail="Duplicate payment detected: this payment has already been used for a soil test.",
            )


def verify_hmac_signature(order_id: str, payment_id: str, signature: str, secret: str) -> bool:
    """Verifies Razorpay HMAC-SHA256 signature (`order_id|payment_id`)."""
    if not (order_id and payment_id and signature and secret):
        return False
    expected = hmac.new(
        secret.encode("utf-8"),
        f"{order_id}|{payment_id}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature.strip())


def verify_payment_and_amount(
    db: Session,
    client,
    expected_amount_inr: Optional[float],
    expected_currency: str = "INR",
    razorpay_order_id: str = "",
    razorpay_payment_id: str = "",
    razorpay_signature: str = "",
    client_payment_id: str = "",
    require_payment: bool = True,
    expected_buyer_email: str = "",
    expected_cart_digest: str = "",
) -> dict:
    """
    Validates Razorpay signature, order_id binding, buyer/cart binding, authoritative
    amount (in paise), currency, and duplicate usage. Fails closed outside development.
    """
    is_dev = settings.is_development()
    rzp_secret = os.getenv("RAZORPAY_KEY_SECRET", settings.RAZORPAY_KEY_SECRET).strip()
    eff_order_id = (razorpay_order_id or "").strip()
    clean_rzp_pay_id = (razorpay_payment_id or "").strip()
    clean_client_pay_id = (client_payment_id or "").strip()

    if clean_rzp_pay_id and clean_client_pay_id and clean_rzp_pay_id != clean_client_pay_id:
        raise HTTPException(
            status_code=400,
            detail="Payment ID mismatch between request fields.",
        )

    eff_pay_id = (clean_rzp_pay_id or clean_client_pay_id).strip()
    eff_sig = (razorpay_signature or "").strip()

    # Always block duplicate payment IDs regardless of environment
    ensure_payment_not_duplicate(db, payment_id=clean_client_pay_id, razorpay_payment_id=clean_rzp_pay_id)

    has_demo_marker = any(is_demo_payment_marker(x) for x in (eff_order_id, eff_pay_id, eff_sig))
    if not is_dev and has_demo_marker:
        raise HTTPException(
            status_code=400,
            detail="Demo/simulated payment credentials are not permitted in production.",
        )

    # In production (or whenever live Razorpay proof is submitted), require full verification
    should_strict_verify = (not is_dev and require_payment) or bool(eff_sig and not has_demo_marker)
    if not should_strict_verify:
        return {"verified": True, "mode": "development_simulated"}

    if not eff_order_id or not eff_pay_id or not eff_sig:
        raise HTTPException(
            status_code=400,
            detail="Razorpay order ID, payment ID, and signature are required.",
        )

    verify_order_intent(
        eff_order_id,
        expected_buyer_email=expected_buyer_email,
        expected_cart_digest=expected_cart_digest,
    )

    if not rzp_secret:
        raise HTTPException(
            status_code=503,
            detail="Payment verification unavailable: Razorpay secret is not configured.",
        )

    # 1. Verify cryptographic signature (`order_id|payment_id`)
    sig_ok = False
    if client is not None:
        try:
            client.utility.verify_payment_signature({
                "razorpay_order_id": eff_order_id,
                "razorpay_payment_id": eff_pay_id,
                "razorpay_signature": eff_sig,
            })
            sig_ok = True
        except Exception:
            sig_ok = False
    else:
        sig_ok = verify_hmac_signature(eff_order_id, eff_pay_id, eff_sig, rzp_secret)

    if not sig_ok:
        raise HTTPException(status_code=400, detail="Payment signature verification failed.")

    # 2. Verify authoritative order binding, buyer/cart notes, amount & currency against Razorpay
    if client is not None and expected_amount_inr is not None:
        expected_paise = int(round(float(expected_amount_inr) * 100))
        fetched = None
        fetched_from_payment = False
        try:
            fetched = client.payment.fetch(eff_pay_id)
            fetched_from_payment = True
        except Exception as pay_err:
            if not is_dev:
                print(f"[Razorpay Payment Fetch Error] {pay_err}")
                raise HTTPException(
                    status_code=502,
                    detail="Unable to confirm payment details and order binding with Razorpay.",
                )
            try:
                fetched = client.order.fetch(eff_order_id)
            except Exception as fetch_err:
                print(f"[Razorpay Fetch Error] {fetch_err}")
                raise HTTPException(
                    status_code=502,
                    detail="Unable to confirm payment amount and currency with Razorpay.",
                )

        if not isinstance(fetched, dict):
            raise HTTPException(status_code=502, detail="Invalid response from Razorpay payment lookup.")

        # Bind fetched payment record strictly to expected Razorpay order ID and payment ID
        if fetched_from_payment:
            fetched_pay_id = str(fetched.get("id") or "").strip()
            if fetched_pay_id and fetched_pay_id != eff_pay_id:
                raise HTTPException(
                    status_code=400,
                    detail="Fetched Razorpay payment ID does not match submitted payment ID.",
                )
            fetched_order_id = str(fetched.get("order_id") or "").strip()
            if not is_dev:
                if not fetched_order_id or fetched_order_id != eff_order_id:
                    raise HTTPException(
                        status_code=400,
                        detail="Razorpay payment is not bound to the expected order ID.",
                    )
            elif fetched_order_id and fetched_order_id != eff_order_id:
                raise HTTPException(
                    status_code=400,
                    detail="Razorpay payment is not bound to the expected order ID.",
                )

        notes = fetched.get("notes")
        if isinstance(notes, dict):
            note_buyer = str(notes.get("buyer_email") or "").strip().lower()
            clean_buyer = (expected_buyer_email or "").strip().lower()
            if note_buyer and clean_buyer and note_buyer != clean_buyer:
                raise HTTPException(
                    status_code=403,
                    detail="Payment belongs to another buyer.",
                )
            note_digest = str(notes.get("cart_digest") or "").strip()
            clean_digest = (expected_cart_digest or "").strip()
            if note_digest and clean_digest and note_digest != clean_digest:
                raise HTTPException(
                    status_code=400,
                    detail="Payment was authorized for a different cart.",
                )

        fetched_currency = str(fetched.get("currency", "")).upper().strip()
        if fetched_currency != expected_currency.upper():
            raise HTTPException(
                status_code=400,
                detail=f"Payment currency mismatch: expected {expected_currency.upper()}, got {fetched_currency or 'unknown'}.",
            )

        fetched_amount = int(fetched.get("amount", -1))
        if fetched_amount != expected_paise:
            raise HTTPException(
                status_code=400,
                detail=f"Payment amount mismatch: expected {expected_paise} paise, got {fetched_amount} paise.",
            )

        p_status = str(fetched.get("status", "")).lower().strip()
        allowed_statuses = ("captured", "authorized", "paid") if not is_dev else (
            "captured", "authorized", "paid", "created", "attempted"
        )
        if not is_dev:
            if not p_status or p_status not in allowed_statuses:
                raise HTTPException(status_code=400, detail=f"Invalid payment status: {p_status or 'unknown'}.")
        elif p_status and p_status not in allowed_statuses:
            raise HTTPException(status_code=400, detail=f"Invalid payment status: {p_status}.")

    return {"verified": True, "mode": "razorpay_verified"}
