"""M5: Shipments list, filters, timeline, and TMS sync endpoints."""

from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.config import get_settings
from app.db.repository import Repository
from app.services.conversation_service import ConversationService
from app.tms.client import ResilientTMSClient

router = APIRouter(prefix="/api/shipments", tags=["shipments"])


class SyncTMSRequest(BaseModel):
    tms_api_key: Optional[str] = None
    page_size: int = 25
    max_pages: int = 3


def _public_shipment(row: dict) -> dict:
    """Strip raw PII fields before returning shipment rows to the Ops Console."""
    return {
        "awb": row["awb"],
        "brand_id": row["brand_id"],
        "brand_name": row.get("brand_name") or row["brand_id"],
        "order_id": row["order_id"],
        "pincode": row["pincode"],
        "cod_amount": row["cod_amount"],
        "failure_reason": row["failure_reason"],
        "attempt_number": row["attempt_number"],
        "status": row["status"],
        "detected_language": row["detected_language"],
        "resolved_action": row["resolved_action"],
        "tms_synced": bool(row["tms_synced"]),
        "conversation_id": row.get("conversation_id"),
        "conversation_state": row.get("conversation_state"),
        "human_takeover": bool(row.get("human_takeover")),
        "reminder_sent": bool(row.get("reminder_sent")),
        "first_contacted_at": row["first_contacted_at"],
        "resolved_at": row["resolved_at"],
        "created_at": row["created_at"],
    }


@router.get("")
def list_shipments(
    status: Optional[str] = Query(default=None),
    reason: Optional[str] = Query(default=None),
    language: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    limit: int = Query(default=200, ge=1, le=500),
):
    repo = Repository()
    rows = repo.list_shipments(
        status=status,
        reason=reason,
        language=language,
        search=search,
        limit=limit,
    )
    return {"items": [_public_shipment(r) for r in rows]}


@router.get("/{awb}/timeline")
def get_shipment_timeline(awb: str):
    repo = Repository()
    shipment = repo.get_shipment(awb)
    if not shipment:
        raise HTTPException(status_code=404, detail=f"Shipment {awb} not found.")
    return {"awb": awb, "events": repo.list_events(awb)}


@router.post("/sync")
async def sync_from_tms(req: SyncTMSRequest):
    repo = Repository()
    api_key = req.tms_api_key or get_settings().tms_api_key
    if not api_key:
        raise HTTPException(status_code=400, detail="Provide tms_api_key or set TMS_API_KEY in .env.")
    client = ResilientTMSClient(api_key=api_key, repo=repo)
    page_res = await client.fetch_all_ndrs(page_size=req.page_size, max_pages=req.max_pages)
    for ndr in page_res.items:
        repo.upsert_shipment(
            {
                "awb": ndr.awb,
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
    return {"pages_fetched": page_res.pages_fetched, "total_synced": page_res.total_fetched}


@router.post("/{awb}/start")
async def start_shipment_conversation(awb: str, language: str = Query(default="en")):
    service = ConversationService()
    return await service.start_conversation(awb=awb, fetch_from_tms=False, language=language)
