"""Prompt templates, reason-aware openers, and multilingual confirmation strings."""

from typing import Dict, List, Optional

OPENING_MESSAGES: Dict[str, Dict[str, str]] = {
    "unreachable": {
        "en": "Hi! Our delivery partner tried reaching you for your order (AWB {awb}, COD ₹{cod}). Could you share a convenient date and time slot (morning/afternoon/evening) for a re-attempt? Reply STOP anytime to opt out.",
        "hi": "नमस्ते! हमारे डिलीवरी पार्टनर ने आपके ऑर्डर (AWB {awb}, COD ₹{cod}) के लिए संपर्क करने की कोशिश की थी। कृपया पुनः डिलीवरी के लिए अपनी सुविधा अनुसार तारीख और समय (सुबह/दोपहर/शाम) बताएं।",
        "hinglish": "Hi! Hamare delivery partner ne aapke order (AWB {awb}, COD ₹{cod}) ke liye call kiya tha par connect nahi ho paya. Please convenient date aur time slot (subah/dopahar/shaam) bata dijiye.",
        "ta": "வணக்கம்! உங்கள் ஆர்டருக்காக (AWB {awb}, COD ₹{cod}) எங்கள் டெலிவரி பார்ட்னர் தொடர்பு கொள்ள முயற்சித்தார். மீண்டும் டெலிவரி செய்ய உங்களுக்கு வசதியான தேதி மற்றும் நேரத்தை (காலை/மதியம்/மாலை) தெரிவிக்கவும்.",
    },
    "wrong_address": {
        "en": "Hi! Our delivery partner couldn't locate the address for your order (AWB {awb}, COD ₹{cod}). Could you share the corrected address, a nearby landmark, and the 6-digit pincode? Reply STOP to opt out.",
        "hi": "नमस्ते! हमारे डिलीवरी पार्टनर को आपके ऑर्डर (AWB {awb}, COD ₹{cod}) का पता नहीं मिल पाया। कृपया सही पता, पास का लैंडमार्क और 6 अंकों का पिनकोड साझा करें।",
        "hinglish": "Hi! Hamare delivery partner ko aapke order (AWB {awb}, COD ₹{cod}) ka address nahi mil paya. Please sahi address, nearby landmark aur 6-digit pincode share kar dijiye.",
        "ta": "வணக்கம்! உங்கள் ஆர்டருக்கான (AWB {awb}, COD ₹{cod}) முகவரியை எங்கள் டெலிவரி பார்ட்னரால் கண்டுபிடிக்க முடியவில்லை. சரியான முகவரி, அருகிலுள்ள அடையாளம் மற்றும் 6 இலக்க பின்கோடை பகிரவும்.",
    },
    "not_ordered": {
        "en": "Hi! Our delivery partner noted you weren't expecting order (AWB {awb}, COD ₹{cod}). Would you like us to re-attempt delivery on another day, or confirm returning the order to the brand? Reply STOP to opt out.",
        "hi": "नमस्ते! हमारे डिलीवरी पार्टनर के अनुसार आपको ऑर्डर (AWB {awb}, COD ₹{cod}) की जानकारी नहीं थी। क्या आप इसे किसी और दिन डिलीवर करवाना चाहेंगे या वापस भेजने की पुष्टि करें?",
        "hinglish": "Hi! Hamare delivery partner ne update kiya ki aap order (AWB {awb}, COD ₹{cod}) expect nahi kar rahe the. Kya hum re-attempt karein ya return confirm kar dein?",
        "ta": "வணக்கம்! ஆர்டர் (AWB {awb}, COD ₹{cod}) நீங்கள் எதிர்பார்க்கவில்லை என தகவல் கிடைத்தது. மீண்டும் டெலிவரி செய்யவா அல்லது ஆர்டரை திருப்பி அனுப்ப உறுதிப்படுத்தவா?",
    },
    "refused": {
        "en": "Hi! Our delivery partner reported that order (AWB {awb}, COD ₹{cod}) was declined at delivery. Would you like to reschedule, switch to prepaid, or confirm returning the order? Reply STOP to opt out.",
        "hi": "नमस्ते! हमारे डिलीवरी पार्टनर के अनुसार ऑर्डर (AWB {awb}, COD ₹{cod}) डिलीवरी के समय स्वीकार नहीं किया गया। क्या आप इसे रीशेड्यूल करना चाहते हैं, प्रीपेड में बदलना चाहते हैं, या वापसी की पुष्टि करें?",
        "hinglish": "Hi! Hamare delivery partner ne bataya ki order (AWB {awb}, COD ₹{cod}) refuse hua hai. Kya aap reschedule, prepaid switch, ya return confirm karna chahenge?",
        "ta": "வணக்கம்! ஆர்டர் (AWB {awb}, COD ₹{cod}) டெலிவரியின் போது மறுக்கப்பட்டது என தகவல் கிடைத்தது. மீண்டும் தேதி மாற்றவா, ப்ரீபெய்டாக மாற்றவா, அல்லது திருப்பி அனுப்ப உறுதிப்படுத்தவா?",
    },
}

REMINDER_MESSAGES: Dict[str, str] = {
    "en": "Quick reminder: we're still waiting to confirm delivery for order AWB {awb}. Reply with a preferred slot, updated address, or 'return' so we can update our courier.",
    "hi": "छोटा सा रिमाइंडर: हम आपके ऑर्डर AWB {awb} की डिलीवरी पुष्टि का इंतज़ार कर रहे हैं। कृपया पसंदीदा समय, सही पता या 'वापस' लिखकर जवाब दें।",
    "hinglish": "Friendly reminder: aapke order AWB {awb} ke delivery update ka wait hai. Please convenient slot, sahi address ya 'return' reply kar dijiye.",
    "ta": "சிறிய நினைவூட்டல்: உங்கள் ஆர்டர் AWB {awb} டெலிவரி குறித்த பதிலுக்காக காத்திருக்கிறோம். வசதியான நேரம், சரியான முகவரி அல்லது 'return' என பதிலளிக்கவும்.",
}


def build_opening_message(
    awb: str,
    failure_reason: str,
    cod_amount: float,
    language: str = "en",
    brand_name: Optional[str] = None,
) -> str:
    reason_key = failure_reason if failure_reason in OPENING_MESSAGES else "unreachable"
    lang_key = language if language in OPENING_MESSAGES[reason_key] else "en"
    msg = OPENING_MESSAGES[reason_key][lang_key].format(
        awb=awb,
        cod=f"{cod_amount:.0f}" if cod_amount else "0",
    )
    if brand_name and brand_name != "Dellivery Partner Brand" and lang_key == "en":
        msg = msg.replace("your order (", f"your {brand_name} order (")
    return msg


def build_reminder_message(awb: str, language: str = "en") -> str:
    lang_key = language if language in REMINDER_MESSAGES else "en"
    return REMINDER_MESSAGES[lang_key].format(awb=awb)


def build_confirmation_summary(action: str, outcome: dict, language: str = "en") -> str:
    parts: List[str] = []
    if action == "reattempt_scheduled":
        when = outcome.get("target_date") or "tomorrow"
        slot = outcome.get("slot") or "any time"
        parts.append(f"re-attempt on {when} ({slot} slot)")
    elif action == "address_updated":
        addr = outcome.get("corrected_address") or "updated address"
        lm = outcome.get("landmark")
        pin = outcome.get("pincode")
        detail = addr
        if lm:
            detail += f", near {lm}"
        if pin:
            detail += f" - {pin}"
        parts.append(f"address update to {detail}")
    elif action == "switch_prepaid":
        parts.append("switching payment to prepaid")
    elif action == "rto_confirmed":
        parts.append("returning this order to the brand (RTO)")
    else:
        parts.append(action)

    summary = ", ".join(parts)
    templates = {
        "en": f"Please confirm: should I go ahead with {summary}? Reply YES to confirm or tell me what to change.",
        "hi": f"कृपया पुष्टि करें: क्या मैं {summary} के साथ आगे बढ़ूँ? पुष्टि करने के लिए 'हाँ' लिखें।",
        "hinglish": f"Please confirm karein: kya main {summary} update kar doon? Confirm karne ke liye 'haan' ya 'yes' reply karein.",
        "ta": f"உறுதிப்படுத்தவும்: {summary} செய்யலாமா? உறுதிப்படுத்த 'ஆம்' அல்லது 'yes' என பதிலளிக்கவும்.",
    }
    return templates.get(language, templates["en"])


def build_system_prompt(
    awb: str,
    failure_reason: str,
    cod_amount: float,
    brand_name: str,
    tone: str,
    allowed_actions: List[str],
    supported_languages: List[str],
    pending_outcome: Optional[dict],
) -> str:
    return f"""You are Dellivery NDR Rescue, a concise WhatsApp delivery resolution assistant for {brand_name}.
Shipment context:
- AWB: {awb}
- Failure reason: {failure_reason}
- COD Amount: ₹{cod_amount:.0f}
- Brand tone: {tone}
- Allowed actions: {', '.join(allowed_actions)}
- Supported languages: {', '.join(supported_languages)}
- Currently pending confirmation outcome: {pending_outcome or 'None'}

Strict Rules:
1. Automatically detect the customer's language and reply in THAT EXACT language:
   - English -> 'en'
   - Hindi in Devanagari script -> 'hi'
   - Hinglish (Hindi in Latin script) -> 'hinglish'
   - Tamil in Tamil script -> 'ta'
2. Extract structured resolution fields:
   - action: one of 'reattempt_scheduled', 'address_updated', 'switch_prepaid', 'rto_confirm' (use 'rto_confirmed') or null.
   - target_date (YYYY-MM-DD if known or relative like 'tomorrow'), slot ('morning'|'afternoon'|'evening'|'any'), corrected_address, pincode (6 digits), landmark, payment_mode ('prepaid'|'cod').
3. NEVER claim the TMS is already updated until the customer explicitly confirms.
   - When you have enough info for an action, set intent='provide_info' and ready_for_confirmation=true and ask the customer to confirm YES/NO.
   - When the customer confirms a pending outcome (e.g., yes/ok/haan/confirmed/ஆம்), set intent='confirm'.
   - When the customer clearly refuses the order or says they did not order and want it returned, propose rto_confirmed (or if already confirmed, set intent='confirm').
4. NEVER promise refunds, discounts, cashback, coupons, or waivers.
5. Keep replies short (1-3 sentences), WhatsApp-friendly, and polite.
6. Preserve PII placeholder tokens like <PHONE_1>, <EMAIL_1>, <ADDR_NO_1>, <NAME_1> verbatim if referenced.
7. If the message is off-topic or abusive, respond politely and set should_close=true.

Return ONLY valid JSON matching this schema:
{{
  "reply": "string",
  "detected_language": "en|hi|hinglish|ta",
  "intent": "provide_info|confirm|decline_confirm|refuse|off_topic|abuse|unclear",
  "outcome": {{
    "action": "reattempt_scheduled|address_updated|switch_prepaid|rto_confirmed|null",
    "target_date": "string|null",
    "slot": "string|null",
    "corrected_address": "string|null",
    "pincode": "string|null",
    "landmark": "string|null",
    "payment_mode": "string|null",
    "notes": "string|null"
  }},
  "ready_for_confirmation": true/false,
  "should_close": true/false,
  "confidence": 0.0-1.0
}}"""
