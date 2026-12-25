"""Bonus: Indian pincode format validation and serviceability check."""

import re
from dataclasses import dataclass
from typing import Optional

PINCODE_RE = re.compile(r"\b([1-9]\d{5})\b")

# Simulated non-serviceable remote/embargoed test pincodes for demo & eval realism
NON_SERVICEABLE_PINCODES = {
    "000000", "999999", "799999", "194999", "744301",
}

PINCODE_REGION_MAP = {
    "1": "Delhi / North India",
    "2": "Uttar Pradesh / Uttarakhand",
    "3": "Rajasthan / Gujarat",
    "4": "Maharashtra / Goa / MP",
    "5": "Andhra Pradesh / Telangana / Karnataka",
    "6": "Tamil Nadu / Kerala",
    "7": "West Bengal / East / North-East",
    "8": "Bihar / Jharkhand",
    "9": "Army Postal Service (Limited COD)",
}


@dataclass
class PincodeCheckResult:
    pincode: str
    is_valid: bool
    is_serviceable: bool
    region: Optional[str] = None
    reason: Optional[str] = None


def extract_pincode(text: str) -> Optional[str]:
    match = PINCODE_RE.search(text or "")
    return match.group(1) if match else None


def check_serviceability(pincode: Optional[str]) -> PincodeCheckResult:
    pin = (pincode or "").strip()
    if not re.fullmatch(r"[1-9]\d{5}", pin):
        return PincodeCheckResult(
            pincode=pin,
            is_valid=False,
            is_serviceable=False,
            reason="Pincode must be a valid 6-digit Indian postal code.",
        )
    if pin in NON_SERVICEABLE_PINCODES:
        return PincodeCheckResult(
            pincode=pin,
            is_valid=True,
            is_serviceable=False,
            region=PINCODE_REGION_MAP.get(pin[0]),
            reason="This pincode is currently outside our serviceable delivery network.",
        )
    return PincodeCheckResult(
        pincode=pin,
        is_valid=True,
        is_serviceable=True,
        region=PINCODE_REGION_MAP.get(pin[0], "India"),
    )
