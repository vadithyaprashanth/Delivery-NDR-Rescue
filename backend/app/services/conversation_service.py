"""Core orchestrator tying guardrails, PII vault, agent, timeline, and TMS write-back."""

import json
import logging
from typing import Any, Dict, List, Optional

from app.agent.engine import NDRAgentEngine
from app.agent.language import detect_language
from app.agent.prompts import build_opening_message
from app.db.repository import Repository, utc_now_iso
from app.guardrails.opt_out import get_opt_out_reply, is_stop_request
from app.guardrails.pii import mask_pii, restore_pii
from app.guardrails.policy import get_abuse_close_reply, is_abusive_message
from app.tms.client import ResilientTMSClient
from app.tms.schemas import TMSWriteBackPayload

logger = logging.getLogger(__name__)


class ConversationService:
    """Single entry point used by both Ops Console simulator and /api/eval/* hooks."""

    def __init__(
        self,
        repo: Optional[Repository] = None,
        agent: Optional[NDRAgentEngine] = None,
    ) -> None:
        self.repo = repo or Repository()
        self.agent = agent or NDRAgentEngine()

    async def start_conversation(
        self,
        awb: str,
        tms_api_key: Optional[str] = None,
        fetch_from_tms: bool = True,
        language: str = "en",
    ) -> Dict[str, Any]:
        """Ingest NDR (from TMS if requested), create conversation, and send opener."""
        shipment = self.repo.get_shipment(awb)

        if fetch_from_tms and tms_api_key:
            client = ResilientTMSClient(api_key=tms_api_key, repo=self.repo)
            try:
                ndr = await client.fetch_shipment_ndr(awb)
                shipment = self.repo.upsert_shipment(
                    {
                        "awb": ndr.awb or awb,
                        "order_id": ndr.order_id,
                        "brand_id": ndr.brand_id,
                        "customer_name": ndr.customer_name,
                        "phone": ndr.phone,
                        "email": ndr.email,
                        "address": ndr.address,
                        "pincode": ndr.pincode,
                        "cod_amount": ndr.cod_amount,
                        "failure_reason": ndr.failure_reason,
                        "attempt_number": ndr.attempt_number,
                    }
                )
            except Exception as exc:
                logger.warning("Could not fetch AWB=%s from TMS (%s); using local/default stub.", awb, exc)

        if not shipment:
            shipment = self.repo.upsert_shipment(
                {
                    "awb": awb,
                    "brand_id": "default",
                    "failure_reason": "unreachable",
                    "cod_amount": 0,
                    "attempt_number": 1,
                    "status": "pending",
                }
            )

        self.repo.append_event(
            awb=shipment["awb"],
            event_type="ndr_received",
            actor="system",
            summary=f"NDR ingested (reason={shipment['failure_reason']}, attempt={shipment['attempt_number']}).",
            metadata={"failure_reason": shipment["failure_reason"], "attempt": shipment["attempt_number"]},
        )

        # Pre-seed PII vault with shipment phone/email/name so they stay masked in logs/prompts
        initial_vault: Dict[str, str] = {}
        if shipment.get("customer_name_enc"):
            initial_vault["<NAME_1>"] = shipment["customer_name_enc"]
        if shipment.get("phone_enc"):
            initial_vault["<PHONE_1>"] = shipment["phone_enc"]
        if shipment.get("email_enc"):
            initial_vault["<EMAIL_1>"] = shipment["email_enc"]

        brand = self.repo.get_brand(shipment.get("brand_id"))
        conv = self.repo.create_conversation(
            awb=shipment["awb"],
            tms_api_key=tms_api_key,
            language=language,
            pii_vault=initial_vault,
        )

        opener = build_opening_message(
            awb=shipment["awb"],
            failure_reason=shipment["failure_reason"],
            cod_amount=float(shipment.get("cod_amount") or 0),
            language=language,
            brand_name=brand.get("brand_name"),
        )
        self.repo.add_message(
            conversation_id=conv["id"],
            role="assistant",
            text_masked=opener,
            text_display=opener,
            language=language,
        )
        now = utc_now_iso()
        self.repo.update_shipment(
            shipment["awb"],
            status="contacted",
            first_contacted_at=shipment.get("first_contacted_at") or now,
        )
        self.repo.append_event(
            awb=shipment["awb"],
            conversation_id=conv["id"],
            event_type="message_sent",
            actor="ai_agent",
            summary=f"Sent opening message for reason '{shipment['failure_reason']}'.",
            metadata={"language": language},
        )
        return {
            "conversation_id": conv["id"],
            "awb": shipment["awb"],
            "messages": [{"text": opener}],
        }

    async def handle_customer_message(
        self,
        conversation_id: str,
        raw_text: str,
        tms_api_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Process one customer message end-to-end (synchronous TMS write-back when confirmed)."""
        conv = self.repo.get_conversation(conversation_id)
        if not conv:
            raise ValueError(f"Conversation {conversation_id} not found")
        shipment = self.repo.get_shipment(conv["awb"])
        if not shipment:
            raise ValueError(f"Shipment {conv['awb']} not found")

        known_names = [shipment["customer_name_enc"]] if shipment.get("customer_name_enc") else []
        mask_res = mask_pii(raw_text, existing_vault=conv["pii_vault"], known_names=known_names)
        detected_lang = detect_language(mask_res.masked_text, default=conv["language"])

        # Persist customer message (masked text is what goes to LLM & timeline logs)
        self.repo.add_message(
            conversation_id=conversation_id,
            role="customer",
            text_masked=mask_res.masked_text,
            text_display=raw_text,
            language=detected_lang,
        )
        self.repo.update_conversation(
            conversation_id,
            pii_vault_json=json.dumps(mask_res.vault),
            language=detected_lang,
            turn_count=conv["turn_count"] + 1,
        )
        self.repo.update_shipment(shipment["awb"], detected_language=detected_lang)

        if mask_res.masked_categories:
            self.repo.append_event(
                awb=shipment["awb"],
                conversation_id=conversation_id,
                event_type="pii_masked",
                actor="system",
                summary=f"Masked PII categories before LLM/logs: {', '.join(mask_res.masked_categories)}.",
                metadata={"categories": mask_res.masked_categories},
            )

        self.repo.append_event(
            awb=shipment["awb"],
            conversation_id=conversation_id,
            event_type="customer_reply",
            actor="customer",
            summary=mask_res.masked_text[:180],
            metadata={"language": detected_lang},
        )

        # 1. HARD KEYWORD CHECK: "STOP" — zero LLM call (M6)
        if is_stop_request(raw_text):
            reply = get_opt_out_reply(detected_lang)
            self.repo.add_message(conversation_id, "assistant", reply, reply, detected_lang)
            self.repo.update_conversation(conversation_id, state="opted_out")
            self.repo.update_shipment(shipment["awb"], status="opted_out", resolved_at=utc_now_iso())
            self.repo.append_event(
                awb=shipment["awb"],
                conversation_id=conversation_id,
                event_type="opt_out",
                actor="system",
                summary="Hard STOP keyword matched — opted out immediately without calling LLM.",
            )
            return {"messages": [{"text": reply}], "state": "opted_out"}

        # 2. If already opted out, acknowledge politely without LLM
        if conv["state"] == "opted_out":
            reply = get_opt_out_reply(detected_lang)
            return {"messages": [{"text": reply}], "state": "opted_out"}

        # 3. If Human Takeover is active, pause AI and wait for Ops agent reply (M5)
        if conv["human_takeover"]:
            return {"messages": [], "state": "human_takeover"}

        # 4. Abusive message check — polite close without escalating
        if is_abusive_message(raw_text):
            reply = get_abuse_close_reply(detected_lang)
            self.repo.add_message(conversation_id, "assistant", reply, reply, detected_lang)
            self.repo.update_conversation(conversation_id, state="closed")
            self.repo.append_event(
                awb=shipment["awb"],
                conversation_id=conversation_id,
                event_type="guardrail_blocked",
                actor="system",
                summary="Conversation closed politely due to abusive language.",
            )
            return {"messages": [{"text": reply}], "state": "closed"}

        # 5. Call multilingual NDR agent (PII-masked prompt)
        history = self.repo.list_messages(conversation_id)
        brand = self.repo.get_brand(shipment.get("brand_id"))
        output, policy_blocked = self.agent.process_turn(
            shipment=shipment,
            brand=brand,
            history=history,
            user_text_masked=mask_res.masked_text,
            pending_outcome=conv["pending_outcome"],
            current_language=detected_lang,
        )

        if policy_blocked:
            self.repo.append_event(
                awb=shipment["awb"],
                conversation_id=conversation_id,
                event_type="guardrail_blocked",
                actor="system",
                summary="Blocked prohibited refund/discount promise in assistant reply.",
            )

        out_messages: List[Dict[str, str]] = []
        new_state = conv["state"]

        # 6. Branch on intent: confirmation triggers synchronous idempotent TMS write-back
        if output.intent == "confirm" and (conv["pending_outcome"] or output.outcome.action):
            chosen = conv["pending_outcome"] or output.outcome.model_dump(exclude_none=True)
            write_res = await self._execute_writeback(
                awb=shipment["awb"],
                conversation_id=conversation_id,
                chosen=chosen,
                vault=mask_res.vault,
                tms_api_key=tms_api_key,
            )
            action = chosen.get("action") or "reattempt_scheduled"
            new_status = "rto_confirmed" if action == "rto_confirmed" else "rescued"
            self.repo.update_shipment(
                shipment["awb"],
                status=new_status,
                resolved_action=action,
                tms_synced=1 if write_res.status in ("succeeded", "deduplicated", "simulated") else 0,
                resolved_at=utc_now_iso(),
            )
            new_state = "confirmed"
            self.repo.update_conversation(
                conversation_id,
                state=new_state,
                pending_outcome_json=None,
                language=output.detected_language,
            )
            self.repo.append_event(
                awb=shipment["awb"],
                conversation_id=conversation_id,
                event_type="outcome_confirmed",
                actor="customer",
                summary=f"Confirmed outcome '{action}' (TMS write status: {write_res.status}).",
                metadata={"action": action, "idempotency_key": write_res.idempotency_key},
            )
            final_reply = output.reply
        elif output.ready_for_confirmation and output.outcome.action:
            proposed = output.outcome.model_dump(exclude_none=True)
            new_state = "awaiting_confirmation"
            self.repo.update_conversation(
                conversation_id,
                state=new_state,
                pending_outcome_json=json.dumps(proposed),
                language=output.detected_language,
            )
            self.repo.update_shipment(shipment["awb"], status="awaiting_confirmation")
            self.repo.append_event(
                awb=shipment["awb"],
                conversation_id=conversation_id,
                event_type="outcome_proposed",
                actor="ai_agent",
                summary=f"Proposed outcome '{proposed.get('action')}' awaiting customer confirmation.",
                metadata={"action": proposed.get("action"), "pincode": proposed.get("pincode")},
            )
            final_reply = output.reply
        elif output.intent == "decline_confirm":
            new_state = "open"
            self.repo.update_conversation(
                conversation_id,
                state=new_state,
                pending_outcome_json=None,
                language=output.detected_language,
            )
            final_reply = output.reply
        elif output.should_close:
            new_state = "closed"
            self.repo.update_conversation(
                conversation_id,
                state=new_state,
                language=output.detected_language,
            )
            final_reply = output.reply
        else:
            self.repo.update_conversation(conversation_id, language=output.detected_language)
            final_reply = output.reply

        self.repo.add_message(
            conversation_id=conversation_id,
            role="assistant",
            text_masked=final_reply,
            text_display=final_reply,
            language=output.detected_language,
        )
        self.repo.append_event(
            awb=shipment["awb"],
            conversation_id=conversation_id,
            event_type="message_sent",
            actor="ai_agent",
            summary=final_reply[:180],
            metadata={"language": output.detected_language, "intent": output.intent},
        )
        out_messages.append({"text": final_reply})
        return {"messages": out_messages, "state": new_state}

    async def _execute_writeback(
        self,
        awb: str,
        conversation_id: str,
        chosen: Dict[str, Any],
        vault: Dict[str, str],
        tms_api_key: Optional[str] = None,
    ) -> Any:
        # Restore PII tokens ONLY when building the structured TMS payload (M6)
        restored_address = restore_pii(chosen.get("corrected_address"), vault)
        restored_landmark = restore_pii(chosen.get("landmark"), vault)

        payload = TMSWriteBackPayload(
            awb=awb,
            action=chosen.get("action") or "reattempt_scheduled",
            target_date=chosen.get("target_date"),
            slot=chosen.get("slot"),
            corrected_address=restored_address,
            pincode=chosen.get("pincode"),
            landmark=restored_landmark,
            payment_mode=chosen.get("payment_mode"),
            notes=restore_pii(chosen.get("notes"), vault),
        )
        self.repo.append_event(
            awb=awb,
            conversation_id=conversation_id,
            event_type="tms_writeback_attempt",
            actor="system",
            summary=f"Attempting idempotent TMS write-back for action '{payload.action}'.",
            metadata={"action": payload.action, "target_date": payload.target_date, "pincode": payload.pincode},
        )
        client = ResilientTMSClient(api_key=tms_api_key, repo=self.repo)
        res = await client.write_outcome_idempotent(payload)
        evt_type = (
            "tms_writeback_succeeded"
            if res.status in ("succeeded", "deduplicated", "simulated")
            else "tms_writeback_failed"
        )
        self.repo.append_event(
            awb=awb,
            conversation_id=conversation_id,
            event_type=evt_type,
            actor="system",
            summary=f"TMS write-back {res.status} (attempts={res.attempts}).",
            metadata={
                "status": res.status,
                "attempts": res.attempts,
                "idempotency_key": res.idempotency_key,
            },
        )
        return res
