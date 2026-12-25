"""Gemini 2.5 Flash structured JSON client with deterministic offline fallback."""

import json
import logging
import re
from datetime import date, timedelta
from typing import Any, Dict, List, Optional

from app.agent.language import detect_language
from app.agent.pincode import check_serviceability, extract_pincode
from app.agent.prompts import build_confirmation_summary
from app.agent.schemas import AgentTurnOutput, ExtractedOutcome
from app.config import get_settings

logger = logging.getLogger(__name__)


def _normalize_date(text: str) -> Optional[str]:
    lower = text.lower()
    today = date.today()
    if any(k in lower for k in ["tomorrow", "kal", "कल", "நாளை"]):
        return (today + timedelta(days=1)).isoformat()
    if any(k in lower for k in ["day after", "parso", "परसों"]):
        return (today + timedelta(days=2)).isoformat()
    if any(k in lower for k in ["today", "aaj", "आज", "இன்று"]):
        return today.isoformat()
    iso_match = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", text)
    if iso_match:
        return iso_match.group(1)
    return None


def _normalize_slot(text: str) -> Optional[str]:
    lower = text.lower()
    if any(k in lower for k in ["morning", "subah", "am", "सुबह", "காலை"]):
        return "morning"
    if any(k in lower for k in ["afternoon", "dopahar", "दोपहर", "மதியம்"]):
        return "afternoon"
    if any(k in lower for k in ["evening", "shaam", "sham", "pm", "शाम", "மாலை"]):
        return "evening"
    return None


def fallback_agent_turn(
    user_text_masked: str,
    pending_outcome: Optional[Dict[str, Any]],
    current_language: str = "en",
) -> AgentTurnOutput:
    """Rule-based structured fallback used when GEMINI_API_KEY is unset or unavailable."""
    lang = detect_language(user_text_masked, default=current_language)
    lower = user_text_masked.strip().lower()

    # Confirmation of pending outcome
    confirm_tokens = {
        "yes", "y", "ok", "okay", "confirm", "confirmed", "sure", "haan", "han",
        "ha", "ji", "theek", "thik", "correct", "yep", "yeah", "go ahead",
        "हाँ", "हा", "जी", "ठीक", "ஆம்", "சரி",
    }
    cleaned_words = re.findall(r"[\w\u0900-\u097F\u0B80-\u0BFF]+", lower)
    if pending_outcome and cleaned_words and any(w in confirm_tokens for w in cleaned_words) and not any(
        neg in lower for neg in ["no", "nahi", "nhi", "not", "wrong", "change", "cancel"]
    ):
        reply_map = {
            "en": "Got it! Updating our delivery partner now.",
            "hi": "धन्यवाद! मैं अभी डिलीवरी पार्टनर को अपडेट कर रहा हूँ।",
            "hinglish": "Done! Main abhi delivery partner ko update kar raha hoon.",
            "ta": "நன்றி! இப்போது டெலிவரி பார்ட்னருக்கு புதுப்பிக்கிறேன்.",
        }
        return AgentTurnOutput(
            reply=reply_map.get(lang, reply_map["en"]),
            detected_language=lang,  # type: ignore[arg-type]
            intent="confirm",
            outcome=ExtractedOutcome(**pending_outcome),
            ready_for_confirmation=False,
            should_close=True,
            confidence=0.92,
        )

    # Decline pending outcome
    if pending_outcome and any(neg in lower for neg in ["no ", "nahi", "nhi", "change", "galat", "wrong"]):
        ask_map = {
            "en": "No problem! What change would you like to make (date/slot, address, prepaid, or return)?",
            "hi": "कोई बात नहीं! आप क्या बदलाव करना चाहेंगे (तारीख/समय, पता, प्रीपेड या वापसी)?",
            "hinglish": "Koi baat nahi! Kya change karna hai—date/slot, address, prepaid ya return?",
            "ta": "பரவாயில்லை! என்ன மாற்றம் செய்ய வேண்டும் (தேதி/நேரம், முகவரி, ப்ரீபெய்ட் அல்லது திரும்ப)?",
        }
        return AgentTurnOutput(
            reply=ask_map.get(lang, ask_map["en"]),
            detected_language=lang,  # type: ignore[arg-type]
            intent="decline_confirm",
            confidence=0.8,
        )

    # Prepaid switch
    if any(k in lower for k in ["prepaid", "online", "upi", "pay online", "प्रीपेड", "ப்ரீபெய்ட்"]):
        outcome = ExtractedOutcome(action="switch_prepaid", payment_mode="prepaid")
        return AgentTurnOutput(
            reply=build_confirmation_summary("switch_prepaid", outcome.model_dump(), lang),
            detected_language=lang,  # type: ignore[arg-type]
            intent="provide_info",
            outcome=outcome,
            ready_for_confirmation=True,
            confidence=0.86,
        )

    # Explicit refusal / return / not ordered
    if any(
        k in lower
        for k in [
            "return", "rto", "cancel", "don't want", "dont want", "not ordered",
            "didn't order", "refuse", "wapas", "mat bhejo", "nahi chahiye",
            "नहीं चाहिए", "वापस", "ரத்து", "வேண்டாம்",
        ]
    ):
        outcome = ExtractedOutcome(action="rto_confirmed", notes="Customer requested return/cancellation")
        return AgentTurnOutput(
            reply=build_confirmation_summary("rto_confirmed", outcome.model_dump(), lang),
            detected_language=lang,  # type: ignore[arg-type]
            intent="refuse",
            outcome=outcome,
            ready_for_confirmation=True,
            confidence=0.88,
        )

    # Address update (pincode / landmark / address hints)
    pin = extract_pincode(user_text_masked)
    has_addr_hint = any(
        k in lower
        for k in [
            "address", "road", "street", "lane", "sector", "nagar", "colony",
            "landmark", "near", "opposite", "opp", "behind", "addr_no", "pata",
            "pin", "pincode", "पता", "முகவரி",
        ]
    )
    if pin or has_addr_hint:
        if pin:
            check = check_serviceability(pin)
            if not check.is_serviceable:
                msg_map = {
                    "en": f"Pincode {pin} isn't serviceable right now ({check.reason}). Please share an alternate serviceable pincode or confirm returning the order.",
                    "hi": f"पिनकोड {pin} अभी सेवा योग्य नहीं है। कृपया दूसरा पिनकोड साझा करें या ऑर्डर वापस करने की पुष्टि करें।",
                    "hinglish": f"Pincode {pin} abhi serviceable nahi hai. Please koi doosra serviceable pincode share karein ya return confirm karein.",
                    "ta": f"பின்கோடு {pin} தற்போது சேவையில் இல்லை. வேறு பின்கோடை பகிரவும் அல்லது ஆர்டரை திருப்பி அனுப்ப உறுதிப்படுத்தவும்.",
                }
                return AgentTurnOutput(
                    reply=msg_map.get(lang, msg_map["en"]),
                    detected_language=lang,  # type: ignore[arg-type]
                    intent="provide_info",
                    outcome=ExtractedOutcome(pincode=pin),
                    ready_for_confirmation=False,
                    confidence=0.85,
                )
        lm_match = re.search(r"(?:near|opposite|opp\.?|behind)\s+([^.,;]{2,40})", user_text_masked, re.IGNORECASE)
        outcome = ExtractedOutcome(
            action="address_updated",
            corrected_address=user_text_masked.strip(),
            pincode=pin,
            landmark=lm_match.group(1).strip() if lm_match else None,
        )
        return AgentTurnOutput(
            reply=build_confirmation_summary("address_updated", outcome.model_dump(), lang),
            detected_language=lang,  # type: ignore[arg-type]
            intent="provide_info",
            outcome=outcome,
            ready_for_confirmation=True,
            confidence=0.82,
        )

    # Re-attempt scheduling (date / slot)
    target_date = _normalize_date(user_text_masked)
    slot = _normalize_slot(user_text_masked)
    if target_date or slot or any(k in lower for k in ["reattempt", "re-attempt", "reschedule", "deliver"]):
        outcome = ExtractedOutcome(
            action="reattempt_scheduled",
            target_date=target_date or (date.today() + timedelta(days=1)).isoformat(),
            slot=slot or "any",
        )
        return AgentTurnOutput(
            reply=build_confirmation_summary("reattempt_scheduled", outcome.model_dump(), lang),
            detected_language=lang,  # type: ignore[arg-type]
            intent="provide_info",
            outcome=outcome,
            ready_for_confirmation=True,
            confidence=0.85,
        )

    # Off-topic / unclear
    clarify_map = {
        "en": "I can help reschedule your delivery, update the address/landmark, switch to prepaid, or confirm returning the order. Which would you prefer?",
        "hi": "मैं आपकी डिलीवरी रीशेड्यूल करने, पता अपडेट करने, प्रीपेड में बदलने या ऑर्डर वापसी की पुष्टि करने में मदद कर सकता हूँ। कृपया बताएं।",
        "hinglish": "Main delivery reschedule, address update, prepaid switch ya return confirm karne mein help kar sakta hoon. Aap kya chahenge?",
        "ta": "உங்கள் டெலிவரியை மாற்ற, முகவரியை புதுப்பிக்க, ப்ரீபெய்டுக்கு மாற்ற அல்லது ஆர்டரை திருப்பி அனுப்ப நான் உதவ முடியும். எதை தேர்வு செய்கிறீர்கள்?",
    }
    return AgentTurnOutput(
        reply=clarify_map.get(lang, clarify_map["en"]),
        detected_language=lang,  # type: ignore[arg-type]
        intent="unclear",
        ready_for_confirmation=False,
        confidence=0.5,
    )


class GeminiAgentClient:
    """Calls Gemini 2.5 Flash for structured JSON extraction, with clean fallback."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self._client: Any = None
        if self.settings.gemini_api_key:
            try:
                from google import genai  # type: ignore

                self._client = genai.Client(api_key=self.settings.gemini_api_key)
            except Exception as exc:
                logger.warning("Failed to initialize google-genai client, using fallback: %s", exc)
                self._client = None

    @property
    def is_live(self) -> bool:
        return self._client is not None

    def generate_turn(
        self,
        system_prompt: str,
        history: List[Dict[str, str]],
        user_text_masked: str,
        pending_outcome: Optional[Dict[str, Any]],
        current_language: str = "en",
    ) -> AgentTurnOutput:
        if not self._client:
            return fallback_agent_turn(
                user_text_masked=user_text_masked,
                pending_outcome=pending_outcome,
                current_language=current_language,
            )

        transcript_lines = []
        for msg in history[-8:]:
            role_label = "Customer" if msg["role"] == "customer" else "Assistant"
            transcript_lines.append(f"{role_label}: {msg['text_masked']}")
        transcript_lines.append(f"Customer: {user_text_masked}")
        full_prompt = system_prompt + "\n\nConversation so far:\n" + "\n".join(transcript_lines)

        try:
            response = self._client.models.generate_content(
                model=self.settings.gemini_model,
                contents=full_prompt,
                config={"response_mime_type": "application/json", "temperature": 0.2},
            )
            raw_text = (response.text or "").strip()
            parsed = json.loads(raw_text)
            usage = getattr(response, "usage_metadata", None)
            prompt_tokens = int(getattr(usage, "prompt_token_count", 0) or 0)
            completion_tokens = int(getattr(usage, "candidates_token_count", 0) or 0)

            outcome_data = parsed.get("outcome") or {}
            # Normalize rto_confirm alias if LLM emitted it
            if outcome_data.get("action") == "rto_confirm":
                outcome_data["action"] = "rto_confirmed"

            lang = parsed.get("detected_language") or detect_language(user_text_masked, current_language)
            if lang not in ("en", "hi", "hinglish", "ta"):
                lang = "en"

            return AgentTurnOutput(
                reply=str(parsed.get("reply") or "").strip() or "Could you confirm how you'd like to proceed?",
                detected_language=lang,
                intent=parsed.get("intent") or "unclear",
                outcome=ExtractedOutcome(**{k: v for k, v in outcome_data.items() if k in ExtractedOutcome.model_fields}),
                ready_for_confirmation=bool(parsed.get("ready_for_confirmation")),
                should_close=bool(parsed.get("should_close")),
                confidence=float(parsed.get("confidence") or 0.7),
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
            )
        except Exception as exc:
            logger.warning("Gemini call failed (%s); falling back to rule engine.", exc)
            return fallback_agent_turn(
                user_text_masked=user_text_masked,
                pending_outcome=pending_outcome,
                current_language=current_language,
            )
