"""Deterministic idempotency key generator for TMS write-backs."""

import hashlib
import re
from typing import Optional


def normalize_text(value: Optional[str]) -> str:
    if not value:
        return ""
    return re.sub(r"\s+", " ", value.strip().lower())


def hash_address(address: Optional[str], pincode: Optional[str] = None, landmark: Optional[str] = None) -> str:
    combined = "|".join([normalize_text(address), normalize_text(pincode), normalize_text(landmark)])
    return hashlib.sha256(combined.encode("utf-8")).hexdigest()[:16]


def build_idempotency_key(
    awb: str,
    action: str,
    target_date: Optional[str] = None,
    address: Optional[str] = None,
    pincode: Optional[str] = None,
    landmark: Optional[str] = None,
) -> str:
    """Build deterministic SHA-256 key: sha256(awb + action + target_date + address_hash).

    Ensures retries after a dropped network response on a write that actually
    succeeded NEVER produce a duplicate reschedule or conflicting TMS mutation.
    """
    addr_hash = hash_address(address, pincode, landmark)
    raw = "|".join([normalize_text(awb), normalize_text(action), normalize_text(target_date), addr_hash])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
