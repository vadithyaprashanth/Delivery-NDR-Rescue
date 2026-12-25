"""Lightweight language detection for English, Hindi script, Hinglish, and Tamil script."""

import re

DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
TAMIL_RE = re.compile(r"[\u0B80-\u0BFF]")

HINGLISH_MARKERS = {
    "kal", "aaj", "subah", "shaam", "dopahar", "baje", "nahi", "nhi", "mat",
    "mera", "meri", "mere", "karo", "krdo", "kardo", "bhejo", "bhej", "dijiye",
    "dena", "lena", "hai", "hain", "hoon", "hu", "nahin", "haan", "han", "ji",
    "theek", "thik", "accha", "acha", "ghar", "pata", "mera", "cancel", "wapas",
    "order", "delivery", "aana", "aao", "mil", "jayega", "paise", "cash",
    "prepaid", "online", "batao", "samajh", "bhai", "yaar", "kripya",
}


def detect_language(text: str, default: str = "en") -> str:
    """Detect one of: 'en', 'hi', 'hinglish', 'ta'."""
    sample = (text or "").strip()
    if not sample:
        return default

    if TAMIL_RE.search(sample):
        return "ta"
    if DEVANAGARI_RE.search(sample):
        return "hi"

    words = re.findall(r"[a-zA-Z]+", sample.lower())
    if not words:
        return default

    hinglish_hits = sum(1 for w in words if w in HINGLISH_MARKERS)
    # Require >= 2 distinct-ish markers or high ratio so short English words ("order", "delivery") stay English
    strong_markers = {
        "kal", "aaj", "subah", "shaam", "dopahar", "baje", "nahi", "nhi",
        "mera", "meri", "mere", "karo", "krdo", "kardo", "bhejo", "dijiye",
        "hai", "hain", "hoon", "nahin", "haan", "theek", "thik", "accha",
        "acha", "ghar", "pata", "wapas", "batao", "bhai", "yaar", "kripya",
    }
    has_strong = any(w in strong_markers for w in words)
    if has_strong and hinglish_hits >= 1:
        return "hinglish"
    if hinglish_hits >= 2 and (hinglish_hits / max(len(words), 1)) >= 0.35:
        return "hinglish"

    return "en"
