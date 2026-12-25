"""Hard STOP opt-out keyword check (M6).

Runs BEFORE the LLM is ever invoked. Guarantees immediate opt-out compliance
with zero token spend and deterministic confirmation messages.
"""

import re

STOP_KEYWORDS = {"stop", "unsubscribe", "optout", "opt-out", "opt out", "dnd"}

OPT_OUT_REPLIES = {
    "en": "You have been unsubscribed from delivery updates for this shipment. We will not send further messages. Reply to our brand support if you need help later.",
    "hi": "इस शिपमेंट के डिलीवरी संदेश अब बंद कर दिए गए हैं। हम आपको और संदेश नहीं भेजेंगे।",
    "hinglish": "Is shipment ke delivery updates band kar diye gaye hain. Hum aapko aur messages nahi bhejenge.",
    "ta": "இந்த பார்சலுக்கான டெலிவரி செய்திகள் நிறுத்தப்பட்டுள்ளன. இனிமேல் உங்களுக்கு செய்திகள் அனுப்பப்படாது.",
}


def is_stop_request(text: str) -> bool:
    """Return True if the customer message is an explicit STOP / opt-out command."""
    normalized = re.sub(r"[^\w\s-]", "", (text or "").strip().lower()).strip()
    if not normalized:
        return False
    if normalized in STOP_KEYWORDS:
        return True
    # Exact standalone STOP word at beginning/end of a short message
    tokens = normalized.split()
    return len(tokens) <= 3 and "stop" in tokens


def get_opt_out_reply(language: str = "en") -> str:
    return OPT_OUT_REPLIES.get(language, OPT_OUT_REPLIES["en"])
