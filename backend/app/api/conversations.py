"""M5: Conversation thread, simulator message, reminder, and Human Takeover endpoints."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.agent.reminders import send_single_reminder
from app.db.repository import Repository
from app.guardrails.pii import mask_pii
from app.services.conversation_service import ConversationService

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


class StartConversationRequest(BaseModel):
    awb: str
    language: str = "en"
    failure_reason: str | None = None
    cod_amount: float | None = None


class MessageRequest(BaseModel):
    text: str


class TakeoverRequest(BaseModel):
    enabled: bool


@router.post("")
async def create_conversation(req: StartConversationRequest):
    repo = Repository()
    if req.failure_reason or req.cod_amount is not None:
        existing = repo.get_shipment(req.awb)
        repo.upsert_shipment(
            {
                "awb": req.awb,
                "brand_id": (existing or {}).get("brand_id") or "default",
                "failure_reason": req.failure_reason or (existing or {}).get("failure_reason") or "unreachable",
                "cod_amount": req.cod_amount if req.cod_amount is not None else (existing or {}).get("cod_amount", 999),
                "attempt_number": (existing or {}).get("attempt_number") or 1,
            }
        )
    service = ConversationService(repo=repo)
    return await service.start_conversation(awb=req.awb, fetch_from_tms=False, language=req.language)


@router.get("/{conversation_id}")
def get_conversation(conversation_id: str):
    repo = Repository()
    conv = repo.get_conversation(conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    shipment = repo.get_shipment(conv["awb"])
    messages = repo.list_messages(conversation_id)
    events = repo.list_events(conv["awb"])
    return {
        "conversation": {
            "id": conv["id"],
            "awb": conv["awb"],
            "state": conv["state"],
            "human_takeover": bool(conv["human_takeover"]),
            "reminder_sent": bool(conv["reminder_sent"]),
            "language": conv["language"],
            "pending_outcome": conv["pending_outcome"],
            "turn_count": conv["turn_count"],
        },
        "shipment": {
            "awb": shipment["awb"],
            "order_id": shipment["order_id"],
            "brand_id": shipment["brand_id"],
            "failure_reason": shipment["failure_reason"],
            "cod_amount": shipment["cod_amount"],
            "pincode": shipment["pincode"],
            "status": shipment["status"],
            "resolved_action": shipment["resolved_action"],
            "tms_synced": bool(shipment["tms_synced"]),
        } if shipment else None,
        "messages": [
            {
                "id": m["id"],
                "role": m["role"],
                "text": m["text_display"],
                "text_masked": m["text_masked"],
                "language": m["language"],
                "is_reminder": bool(m["is_reminder"]),
                "created_at": m["created_at"],
            }
            for m in messages
        ],
        "timeline": events,
    }


@router.post("/{conversation_id}/messages")
async def post_customer_message(conversation_id: str, req: MessageRequest):
    service = ConversationService()
    try:
        return await service.handle_customer_message(conversation_id=conversation_id, raw_text=req.text)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{conversation_id}/takeover")
def toggle_human_takeover(conversation_id: str, req: TakeoverRequest):
    repo = Repository()
    conv = repo.get_conversation(conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    repo.update_conversation(conversation_id, human_takeover=1 if req.enabled else 0)
    if req.enabled:
        repo.update_shipment(conv["awb"], status="human_takeover")
        evt_type = "human_takeover_enabled"
        summary = "Human Takeover enabled — AI agent paused for this conversation."
    else:
        repo.update_shipment(conv["awb"], status="contacted")
        evt_type = "human_takeover_disabled"
        summary = "Human Takeover disabled — AI agent resumed."
    repo.append_event(
        awb=conv["awb"],
        conversation_id=conversation_id,
        event_type=evt_type,
        actor="ops_agent",
        summary=summary,
    )
    return {"conversation_id": conversation_id, "human_takeover": req.enabled}


@router.post("/{conversation_id}/ops-reply")
def send_ops_reply(conversation_id: str, req: MessageRequest):
    repo = Repository()
    conv = repo.get_conversation(conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    masked = mask_pii(req.text, existing_vault=conv["pii_vault"]).masked_text
    msg = repo.add_message(
        conversation_id=conversation_id,
        role="ops_agent",
        text_masked=masked,
        text_display=req.text,
        language=conv["language"],
    )
    repo.append_event(
        awb=conv["awb"],
        conversation_id=conversation_id,
        event_type="ops_reply",
        actor="ops_agent",
        summary=masked[:180],
    )
    return {"message": {"id": msg["id"], "role": msg["role"], "text": msg["text_display"], "created_at": msg["created_at"]}}


@router.post("/{conversation_id}/reminder")
def trigger_reminder(conversation_id: str):
    repo = Repository()
    text = send_single_reminder(repo, conversation_id)
    if not text:
        return {"sent": False, "reason": "Reminder already sent, conversation closed/opted-out, or human takeover active."}
    return {"sent": True, "text": text}
