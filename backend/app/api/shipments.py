"""M5: Shipments list, filters, timeline, and TMS sync endpoints."""

import csv
import io
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.config import get_settings
from app.db.repository import Repository
from app.services.conversation_service import ConversationService
from app.services.risk_service import compute_rto_risk, detect_courier_anomalies
from app.tms.client import ResilientTMSClient, normalize_failure_reason
from app.tms.schemas import TMSWriteBackPayload

router = APIRouter(prefix="/api/shipments", tags=["shipments"])


class SyncTMSRequest(BaseModel):
    tms_api_key: Optional[str] = None
    page_size: int = 25
    max_pages: int = 3


class ImportCsvRequest(BaseModel):
    filename: str = "upload.csv"
    content: str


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
        "rto_risk": compute_rto_risk(row),
    }


@router.get("/anomalies")
def get_courier_anomalies():
    """#3: Detect potential fake NDR attempts, high-COD repeat fails, and pincode refusal spikes."""
    repo = Repository()
    rows = repo.list_shipments(limit=500)
    alerts = detect_courier_anomalies(rows)
    return {"count": len(alerts), "alerts": alerts}


@router.get("")
def list_shipments(
    status: Optional[str] = Query(default=None),
    reason: Optional[str] = Query(default=None),
    language: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    sort: str = Query(default="risk"),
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
    items = [_public_shipment(r) for r in rows]
    if sort == "risk":
        items.sort(key=lambda x: x["rto_risk"]["score"], reverse=True)
    elif sort == "cod":
        items.sort(key=lambda x: x["cod_amount"], reverse=True)
    return {"items": items}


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


@router.post("/import-csv")
async def import_ndrs_csv(req: ImportCsvRequest):
    """Bulk-import NDR shipments from CSV text into SQLite (no multipart dep needed)."""
    text = (req.content or "").lstrip("\ufeff")
    if not text.strip():
        raise HTTPException(status_code=400, detail="CSV content is empty.")

    reader = csv.DictReader(io.StringIO(text))
    repo = Repository()
    imported = 0
    for row in reader:
        awb = (row.get("awb") or row.get("AWB") or row.get("tracking_number") or "").strip()
        if not awb:
            continue
        reason = normalize_failure_reason(
            row.get("failure_reason") or row.get("ndr_reason") or row.get("reason")
        )
        try:
            cod_val = float(row.get("cod_amount") or row.get("amount") or 0)
        except ValueError:
            cod_val = 0.0
        try:
            attempt_val = int(row.get("attempt_number") or row.get("attempts") or 1)
        except ValueError:
            attempt_val = 1

        repo.upsert_shipment(
            {
                "awb": awb,
                "brand_id": (row.get("brand_id") or "default").strip().lower().replace(" ", "-"),
                "order_id": (row.get("order_id") or "").strip() or None,
                "customer_name": (row.get("customer_name") or "").strip() or None,
                "phone": (row.get("phone") or "").strip() or None,
                "email": (row.get("email") or "").strip() or None,
                "address": (row.get("address") or "").strip() or None,
                "pincode": (row.get("pincode") or "").strip() or None,
                "cod_amount": cod_val,
                "failure_reason": reason,
                "attempt_number": attempt_val,
                "detected_language": (row.get("language") or "en").strip().lower() or "en",
            }
        )
        repo.append_event(
            awb=awb,
            event_type="ndr_received",
            actor="ops_agent",
            summary=f"Bulk imported via CSV ({req.filename}, reason={reason}).",
        )
        imported += 1

    return {"imported": imported, "filename": req.filename}


@router.post("/{awb}/replay-writeback")
async def replay_last_writeback(awb: str):
    """Live demo endpoint proving M2 idempotency: replaying a succeeded write returns 'deduplicated'."""
    repo = Repository()
    shipment = repo.get_shipment(awb)
    if not shipment:
        raise HTTPException(status_code=404, detail=f"Shipment {awb} not found.")
    action = shipment.get("resolved_action") or "reattempt_scheduled"

    # Find last recorded write-back payload metadata from timeline or use shipment action
    events = repo.list_events(awb)
    last_attempt = next(
        (e for e in reversed(events) if e["event_type"] == "tms_writeback_attempt"),
        None,
    )
    meta = (last_attempt or {}).get("metadata") or {}
    payload = TMSWriteBackPayload(
        awb=awb,
        action=meta.get("action") or action,
        target_date=meta.get("target_date"),
        pincode=meta.get("pincode") or shipment.get("pincode"),
    )
    client = ResilientTMSClient(api_key="", repo=repo)
    res = await client.write_outcome_idempotent(payload, simulate_if_no_key=True)
    repo.append_event(
        awb=awb,
        event_type="tms_writeback_succeeded" if res.status in ("deduplicated", "succeeded", "simulated") else "tms_writeback_failed",
        actor="system",
        summary=f"Replay test result: {res.status} (key={res.idempotency_key[:12]}…).",
        metadata={"status": res.status, "attempts": res.attempts, "idempotency_key": res.idempotency_key},
    )
    return res.model_dump()
