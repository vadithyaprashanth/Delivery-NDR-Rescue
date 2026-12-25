"""Strict policy guardrails (M6): never promise refunds or discounts, detect abuse."""

import re
from typing import Tuple

# Blocks AI responses that accidentally promise refunds, discounts, cashback, or coupons
FORBIDDEN_PROMISE_PATTERNS = [
    re.compile(r"\b(we(?:'ll| will)?|i(?:'ll| will)?|you(?:'ll| will)?)\s+(?:get|give|issue|process|offer|apply)\s+(?:you\s+)?(?:a\s+)?(?:\d{1,2}%\s+|full\s+|partial\s+|extra\s+|special\s+)?(refund|discount|cashback|coupon|compensation|voucher|waiver)\b", re.IGNORECASE),
    re.compile(r"\b(full|partial|instant)\s+refund\s+(?:is\s+)?(guaranteed|approved|promised|initiated|processed)\b", re.IGNORECASE),
    re.compile(r"\b(\d{1,2}%\s*(?:off|discount)|extra\s+discount|free\s+discount|special\s+discount)\b", re.IGNORECASE),
    re.compile(r"\b(रिफंड\s*देंग|डिस्काउंट\s*देंग|छूट\s*देंग|refund\s*mil\s*jayega|discount\s*mil\s*jayega)\b", re.IGNORECASE),
]

ABUSE_PATTERNS = [
    re.compile(r"\b(idiot|stupid|scam|fraud|bastard|fuck|shit|chutiya|mc|bc|harami|bakwas|pagal)\b", re.IGNORECASE),
]

POLICY_FALLBACK_REPLIES = {
    "en": "I can help reschedule delivery, update your address/landmark, switch to prepaid, or confirm returning the order. I cannot approve refunds or discounts—please contact the brand's support team for those.",
    "hi": "मैं डिलीवरी रीशेड्यूल करने, पता अपडेट करने, प्रीपेड में बदलने या ऑर्डर वापस करने में मदद कर सकता हूँ। रिफंड या डिस्काउंट के लिए कृपया ब्रांड सपोर्ट से संपर्क करें।",
    "hinglish": "Main delivery reschedule, address update, prepaid switch ya RTO confirm karne mein help kar sakta hoon. Refund ya discount main approve nahi kar sakta—uske liye brand support se contact karein.",
    "ta": "டெலிவரி நேரத்தை மாற்ற, முகவரியை புதுப்பிக்க, ப்ரீபெய்டுக்கு மாற்ற அல்லது ஆர்டரை திருப்பி அனுப்ப நான் உதவ முடியும். ரீஃபண்ட் அல்லது தள்ளுபடிக்கு பிராண்ட் சப்போர்ட்டை தொடர்பு கொள்ளவும்.",
}

ABUSE_CLOSE_REPLIES = {
    "en": "I want to keep this respectful and helpful. I'm closing this chat for now—please reach out to the brand's support team whenever you're ready.",
    "hi": "मैं इस बातचीत को सम्मानजनक रखना चाहता हूँ। अभी यह चैट बंद की जा रही है—आवश्यकता होने पर ब्रांड सपोर्ट से संपर्क करें।",
    "hinglish": "Hum is chat ko respectful rakhna chahte hain. Abhi ye conversation close kar raha hoon—zaroorat ho toh brand support se contact karein.",
    "ta": "இந்த உரையாடலை மரியாதையாக வைத்திருக்க விரும்புகிறேன். தற்போதைக்கு இந்த சாட் முடிக்கப்படுகிறது—உதவி தேவைப்பட்டால் பிராண்ட் சப்போர்ட்டை தொடர்பு கொள்ளவும்.",
}


def check_assistant_policy(text: str, language: str = "en") -> Tuple[bool, str]:
    """Return (is_safe, final_text). Replaces unsafe promises with a safe fallback."""
    for pattern in FORBIDDEN_PROMISE_PATTERNS:
        if pattern.search(text or ""):
            return False, POLICY_FALLBACK_REPLIES.get(language, POLICY_FALLBACK_REPLIES["en"])
    return True, text


def is_abusive_message(text: str) -> bool:
    return any(p.search(text or "") for p in ABUSE_PATTERNS)


def get_abuse_close_reply(language: str = "en") -> str:
    return ABUSE_CLOSE_REPLIES.get(language, ABUSE_CLOSE_REPLIES["en"])
