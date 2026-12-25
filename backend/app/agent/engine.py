"""High-level agent engine combining prompts, language hints, pincode checks, and policy filter."""

from typing import Any, Dict, List, Optional

from app.agent.gemini_client import GeminiAgentClient
from app.agent.language import detect_language
from app.agent.pincode import check_serviceability
from app.agent.prompts import build_system_prompt
from app.agent.schemas import AgentTurnOutput
from app.guardrails.policy import check_assistant_policy


class NDRAgentEngine:
    """Stateless turn runner invoked by ConversationService."""

    def __init__(self, gemini_client: Optional[GeminiAgentClient] = None) -> None:
        self.gemini = gemini_client or GeminiAgentClient()

    def process_turn(
        self,
        shipment: Dict[str, Any],
        brand: Dict[str, Any],
        history: List[Dict[str, str]],
        user_text_masked: str,
        pending_outcome: Optional[Dict[str, Any]],
        current_language: str,
    ) -> tuple[AgentTurnOutput, bool]:
        """Run one customer turn. Returns (output, policy_blocked_flag)."""
        detected_hint = detect_language(user_text_masked, default=current_language)

        system_prompt = build_system_prompt(
            awb=shipment["awb"],
            failure_reason=shipment["failure_reason"],
            cod_amount=float(shipment.get("cod_amount") or 0),
            brand_name=brand.get("brand_name", "Dellivery Partner Brand"),
            tone=brand.get("tone", "friendly_concise"),
            allowed_actions=brand.get("allowed_actions", ["reattempt", "address_update", "switch_prepaid", "rto_confirm"]),
            supported_languages=brand.get("supported_languages", ["en", "hi", "hinglish", "ta"]),
            pending_outcome=pending_outcome,
        )

        output = self.gemini.generate_turn(
            system_prompt=system_prompt,
            history=history,
            user_text_masked=user_text_masked,
            pending_outcome=pending_outcome,
            current_language=detected_hint,
        )

        # Bonus: validate extracted pincode serviceability
        if output.outcome.pincode:
            check = check_serviceability(output.outcome.pincode)
            if not check.is_serviceable:
                output.ready_for_confirmation = False
                output.reply = (
                    f"Pincode {output.outcome.pincode} is currently not serviceable "
                    f"({check.reason}). Please share an alternate pincode or confirm returning the order."
                )

        # M6: Post-LLM policy guardrail — never promise refunds or discounts
        is_safe, safe_reply = check_assistant_policy(output.reply, output.detected_language)
        output.reply = safe_reply
        return output, (not is_safe)
