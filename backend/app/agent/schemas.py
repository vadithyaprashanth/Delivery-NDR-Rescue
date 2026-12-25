"""Structured Pydantic schemas for the Gemini NDR conversation agent."""

from typing import Literal, Optional
from pydantic import BaseModel, Field

ActionType = Literal[
    "reattempt_scheduled",
    "address_updated",
    "switch_prepaid",
    "rto_confirmed",
]

IntentType = Literal[
    "provide_info",
    "confirm",
    "decline_confirm",
    "refuse",
    "off_topic",
    "abuse",
    "unclear",
]


class ExtractedOutcome(BaseModel):
    """Structured delivery resolution extracted from customer replies."""

    action: Optional[ActionType] = None
    target_date: Optional[str] = None  # YYYY-MM-DD or normalized label (e.g. tomorrow)
    slot: Optional[str] = None         # morning | afternoon | evening | any
    corrected_address: Optional[str] = None
    pincode: Optional[str] = None
    landmark: Optional[str] = None
    payment_mode: Optional[str] = None # prepaid | cod
    notes: Optional[str] = None


class AgentTurnOutput(BaseModel):
    """Strict JSON contract returned by Gemini (or deterministic fallback)."""

    reply: str = Field(..., description="Customer-facing WhatsApp reply in the detected language.")
    detected_language: Literal["en", "hi", "hinglish", "ta"] = "en"
    intent: IntentType = "unclear"
    outcome: ExtractedOutcome = Field(default_factory=ExtractedOutcome)
    ready_for_confirmation: bool = False
    should_close: bool = False
    confidence: float = 0.7
    prompt_tokens: int = 0
    completion_tokens: int = 0
