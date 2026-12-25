"""PII masking middleware (M6).

Masks phone numbers, emails, house/flat numbers, and known customer names
BEFORE sending prompts to Gemini or writing event logs. Stores a reversible
token map (`vault`) so structured values can be restored ONLY when writing
the confirmed outcome back to the TMS.
"""

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

PHONE_RE = re.compile(r"(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}\b")
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
HOUSE_NO_RE = re.compile(
    r"\b(?:house|flat|apt|apartment|plot|door|block|no\.?|h\.?\s*no\.?|d\.?\s*no\.?|#)\s*[:\-]?\s*[A-Za-z0-9][A-Za-z0-9\/\-]{0,12}\b",
    re.IGNORECASE,
)


@dataclass
class MaskResult:
    masked_text: str
    vault: Dict[str, str]
    masked_categories: List[str] = field(default_factory=list)


def _store_token(vault: Dict[str, str], prefix: str, value: str) -> str:
    # Reuse existing token if identical value was already vaulted
    for token, existing in vault.items():
        if existing == value:
            return token
    index = sum(1 for k in vault if k.startswith(f"<{prefix}_")) + 1
    token = f"<{prefix}_{index}>"
    vault[token] = value
    return token


def mask_pii(
    text: str,
    existing_vault: Optional[Dict[str, str]] = None,
    known_names: Optional[List[str]] = None,
) -> MaskResult:
    """Mask PII in `text` and return the masked string plus updated vault."""
    vault: Dict[str, str] = dict(existing_vault or {})
    categories: List[str] = []
    masked = text or ""

    # 1. Emails
    def _replace_email(match: re.Match[str]) -> str:
        if "email" not in categories:
            categories.append("email")
        return _store_token(vault, "EMAIL", match.group(0))

    masked = EMAIL_RE.sub(_replace_email, masked)

    # 2. Phone numbers (Indian 10-digit mobile with optional +91)
    def _replace_phone(match: re.Match[str]) -> str:
        if "phone" not in categories:
            categories.append("phone")
        return _store_token(vault, "PHONE", match.group(0))

    masked = PHONE_RE.sub(_replace_phone, masked)

    # 3. Exact house/flat/door numbers
    def _replace_house(match: re.Match[str]) -> str:
        if "house_number" not in categories:
            categories.append("house_number")
        return _store_token(vault, "ADDR_NO", match.group(0))

    masked = HOUSE_NO_RE.sub(_replace_house, masked)

    # 4. Known customer name(s) from shipment record
    for name in known_names or []:
        clean = (name or "").strip()
        if len(clean) >= 2:
            pattern = re.compile(re.escape(clean), re.IGNORECASE)
            if pattern.search(masked):
                if "name" not in categories:
                    categories.append("name")
                token = _store_token(vault, "NAME", clean)
                masked = pattern.sub(token, masked)

    return MaskResult(masked_text=masked, vault=vault, masked_categories=categories)


def restore_pii(text: Optional[str], vault: Optional[Dict[str, str]]) -> Optional[str]:
    """Restore masked tokens back to original values ONLY for TMS write-back."""
    if text is None or not vault:
        return text
    restored = text
    for token, original in vault.items():
        restored = restored.replace(token, original)
    return restored
