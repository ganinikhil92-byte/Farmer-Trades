"""
Farmer Trades — Shared API Security Utilities.
Provides server-side sliding-window rate limiting with Retry-After,
SQL-safe sort/pagination whitelisting, and magic-byte file upload validation.
"""

import math
import os
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Optional, Set, Tuple
from fastapi import HTTPException, Request, status


# In-memory sliding-window store: "<bucket>:<key>" -> deque[timestamps]
# Note: For multi-worker / multi-instance Render deployments, back this with Redis.
_rate_buckets: Dict[str, Deque[float]] = defaultdict(deque)


def get_client_ip(request: Optional[Request]) -> str:
    """Extracts client IP safely honoring X-Forwarded-For."""
    if not request:
        return "unknown"
    forwarded = request.headers.get("x-forwarded-for", "").strip()
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def enforce_rate_limit(
    request: Optional[Request],
    bucket: str,
    max_requests: int,
    window_seconds: int,
    user_key: str = "",
) -> None:
    """
    Sliding-window rate limiter keyed by bucket + IP + optional authenticated user key.
    Raises HTTP 429 with a Retry-After header when the limit is exceeded.
    """
    if os.environ.get("DISABLE_RATE_LIMITS", "").lower() == "true":
        return

    client_ip = get_client_ip(request)
    composite_key = f"{bucket}:{client_ip}:{user_key.lower().strip()}" if user_key else f"{bucket}:{client_ip}"

    now = time.time()
    q = _rate_buckets[composite_key]
    while q and (now - q[0]) > window_seconds:
        q.popleft()

    if len(q) >= max_requests:
        oldest = q[0]
        retry_after = max(1, int(math.ceil(window_seconds - (now - oldest))))
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please wait before retrying.",
            headers={"Retry-After": str(retry_after)},
        )

    q.append(now)


def clear_rate_limits() -> None:
    """Clears rate limit buckets (used by automated tests)."""
    _rate_buckets.clear()


def validate_safe_sort(
    sort_by: Optional[str],
    sort_dir: Optional[str],
    allowed_columns: Set[str],
    default_col: str = "id",
) -> Tuple[str, str]:
    """Whitelists sort column and direction to prevent dynamic SQL injection."""
    col = (sort_by or default_col).strip()
    if col not in allowed_columns:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid sort field. Allowed values: {', '.join(sorted(allowed_columns))}",
        )
    direction = (sort_dir or "desc").strip().lower()
    if direction not in ("asc", "desc"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid sort direction. Must be 'asc' or 'desc'.",
        )
    return col, direction


def validate_soil_report_content(contents: bytes, filename: str) -> str:
    """
    Validates soil report upload size (<= 5MB), extension, and actual file magic bytes.
    Accepts genuine PDF, JPG/JPEG, and PNG files only.
    """
    if len(contents) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File size exceeds the 5 MB limit.")
    if len(contents) < 8:
        raise HTTPException(status_code=400, detail="Uploaded file is empty or corrupted.")

    ext = os.path.splitext(os.path.basename(filename))[1].lower()
    if ext not in (".pdf", ".jpg", ".jpeg", ".png"):
        raise HTTPException(
            status_code=400,
            detail="File format not supported. Only PDF, JPG, and PNG are permitted.",
        )

    is_pdf = contents.startswith(b"%PDF-")
    is_jpeg = contents.startswith(b"\xff\xd8\xff")
    is_png = contents.startswith(b"\x89PNG\r\n\x1a\n")

    if ext == ".pdf" and not is_pdf:
        raise HTTPException(status_code=400, detail="Invalid PDF content: file signature mismatch.")
    if ext in (".jpg", ".jpeg") and not is_jpeg:
        raise HTTPException(status_code=400, detail="Invalid JPEG content: file signature mismatch.")
    if ext == ".png" and not is_png:
        raise HTTPException(status_code=400, detail="Invalid PNG content: file signature mismatch.")

    return ext


def safe_resolve_in_dir(base_dir: str, filename: str) -> str:
    """Resolves a filename inside `base_dir` while blocking path traversal attempts."""
    clean_name = os.path.basename(filename or "")
    if not clean_name or clean_name in (".", ".."):
        raise HTTPException(status_code=400, detail="Invalid filename.")
    base_real = os.path.realpath(base_dir)
    target_real = os.path.realpath(os.path.join(base_real, clean_name))
    if not target_real.startswith(base_real + os.sep):
        raise HTTPException(status_code=400, detail="Invalid file path.")
    return target_real
