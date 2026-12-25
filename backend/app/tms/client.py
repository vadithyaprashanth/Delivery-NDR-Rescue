"""Resilient async client for the hosted Dellivery Mock TMS Sandbox.

Features (M2):
- Sliding-window rate limiter strictly under 30 req/min (default 25/min).
- Exponential backoff + full jitter on 5xx, 429, and network timeouts.
- Automatic pagination when listing NDR events.
- Idempotent write-backs backed by SQLite idempotency_keys ledger + Idempotency-Key header.
"""

import logging
from typing import Any, Dict, List, Optional

import httpx

from app.config import get_settings
from app.db.repository import Repository
from app.tms.idempotency import build_idempotency_key
from app.tms.rate_limiter import SlidingWindowRateLimiter
from app.tms.retry import RetryableError, retry_with_backoff
from app.tms.schemas import NDREvent, PaginatedNDRResponse, TMSWriteBackPayload, TMSWriteBackResult

logger = logging.getLogger(__name__)

# Shared process-wide limiter so concurrent requests respect the 30 req/min tenant budget.
_shared_rate_limiter = SlidingWindowRateLimiter(
    max_requests=get_settings().tms_rate_limit_per_min,
    window_seconds=60.0,
)


def normalize_failure_reason(raw_reason: Optional[str]) -> str:
    if not raw_reason:
        return "unreachable"
    text = str(raw_reason).lower()
    if any(k in text for k in ["unreach", "no answer", "not reach", "switch", "busy", "call", "ring"]):
        return "unreachable"
    if any(k in text for k in ["address", "incomplete", "wrong", "locate", "landmark", "pincode", "house"]):
        return "wrong_address"
    if any(k in text for k in ["not order", "fake", "didn't order", "cancel", "unknown"]):
        return "not_ordered"
    if any(k in text for k in ["refus", "reject", "no cash", "don't want", "not available"]):
        return "refused"
    return "other"


def parse_ndr_event(raw: Dict[str, Any]) -> NDREvent:
    """Map varied TMS payload shapes into our canonical NDREvent model."""
    customer = raw.get("customer") if isinstance(raw.get("customer"), dict) else {}
    addr_obj = raw.get("address") if isinstance(raw.get("address"), dict) else {}

    awb = str(raw.get("awb") or raw.get("tracking_number") or raw.get("id") or "")
    address_str = (
        addr_obj.get("line1")
        or addr_obj.get("full")
        or (raw.get("address") if isinstance(raw.get("address"), str) else None)
        or raw.get("delivery_address")
        or ""
    )
    pincode = str(
        raw.get("pincode") or raw.get("postal_code") or addr_obj.get("pincode") or ""
    ).strip() or None

    return NDREvent(
        awb=awb,
        order_id=raw.get("order_id") or raw.get("order_ref"),
        brand_id=str(raw.get("brand_id") or raw.get("brand") or "default").lower().replace(" ", "-"),
        customer_name=raw.get("customer_name") or customer.get("name"),
        phone=raw.get("phone") or raw.get("customer_phone") or customer.get("phone"),
        email=raw.get("email") or raw.get("customer_email") or customer.get("email"),
        address=address_str or None,
        pincode=pincode,
        cod_amount=float(raw.get("cod_amount") or raw.get("amount") or raw.get("order_value") or 0),
        failure_reason=normalize_failure_reason(
            raw.get("failure_reason") or raw.get("ndr_reason") or raw.get("reason")
        ),
        attempt_number=int(raw.get("attempt_number") or raw.get("attempts") or 1),
        raw=raw,
    )


class ResilientTMSClient:
    """Async HTTP client wrapping the mock TMS API with retries, rate limits, and idempotency."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        repo: Optional[Repository] = None,
        rate_limiter: Optional[SlidingWindowRateLimiter] = None,
        max_retries: Optional[int] = None,
        timeout_seconds: Optional[float] = None,
    ) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.tms_base_url).rstrip("/")
        self.api_key = api_key or settings.tms_api_key
        self.repo = repo or Repository()
        self.rate_limiter = rate_limiter or _shared_rate_limiter
        self.max_retries = settings.tms_max_retries if max_retries is None else max_retries
        self.timeout_seconds = settings.tms_timeout_seconds if timeout_seconds is None else timeout_seconds

    def _headers(self, extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        if self.api_key:
            headers["X-API-Key"] = self.api_key
            headers["Authorization"] = f"Bearer {self.api_key}"
        if extra:
            headers.update(extra)
        return headers

    async def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
        extra_headers: Optional[Dict[str, str]] = None,
    ) -> tuple[Dict[str, Any], int]:
        url = f"{self.base_url}{path}"

        async def _do_call(attempt: int) -> Dict[str, Any]:
            await self.rate_limiter.acquire()
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                resp = await client.request(
                    method=method,
                    url=url,
                    params=params,
                    json=json_body,
                    headers=self._headers(extra_headers),
                )
            if resp.status_code == 429 or resp.status_code >= 500:
                raise RetryableError(
                    f"TMS transient HTTP {resp.status_code} on {method} {path} (attempt {attempt})",
                    status_code=resp.status_code,
                )
            resp.raise_for_status()
            if not resp.content:
                return {"status": "ok"}
            return resp.json()

        return await retry_with_backoff(_do_call, max_retries=self.max_retries)

    async def fetch_shipment_ndr(self, awb: str) -> NDREvent:
        """Read a single shipment's NDR details from the TMS sandbox."""
        last_error: Exception | None = None
        for path in (f"/v1/shipments/{awb}", f"/v1/ndr/{awb}", f"/v1/ndr?awb={awb}"):
            try:
                data, _ = await self._request("GET", path)
                if isinstance(data, dict):
                    if "items" in data and isinstance(data["items"], list) and data["items"]:
                        return parse_ndr_event(data["items"][0])
                    if "data" in data and isinstance(data["data"], dict):
                        return parse_ndr_event(data["data"])
                    if "shipment" in data and isinstance(data["shipment"], dict):
                        return parse_ndr_event(data["shipment"])
                    return parse_ndr_event(data)
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 404:
                    last_error = exc
                    continue
                raise
            except Exception as exc:
                last_error = exc
                continue
        if last_error:
            raise last_error
        raise RuntimeError(f"Could not fetch NDR for AWB {awb}")

    async def fetch_all_ndrs(self, page_size: int = 50, max_pages: int = 10) -> PaginatedNDRResponse:
        """Paginated fetch of NDR events from the TMS sandbox."""
        items: List[NDREvent] = []
        cursor: Optional[str] = None
        page = 1
        pages_fetched = 0

        while pages_fetched < max_pages:
            params: Dict[str, Any] = {"limit": page_size}
            if cursor:
                params["cursor"] = cursor
            else:
                params["page"] = page

            data, _ = await self._request("GET", "/v1/ndr", params=params)
            pages_fetched += 1

            raw_items = (
                data.get("items")
                or data.get("data")
                or data.get("results")
                or data.get("shipments")
                or []
            )
            if not isinstance(raw_items, list) or not raw_items:
                break

            for raw in raw_items:
                if isinstance(raw, dict):
                    evt = parse_ndr_event(raw)
                    if evt.awb:
                        items.append(evt)

            next_cursor = data.get("next_cursor") or data.get("cursor")
            has_more = bool(data.get("has_more"))
            if next_cursor:
                cursor = str(next_cursor)
            elif has_more:
                page += 1
            elif len(raw_items) < page_size:
                break
            else:
                page += 1

        return PaginatedNDRResponse(
            items=items,
            pages_fetched=pages_fetched,
            total_fetched=len(items),
        )

    async def write_outcome_idempotent(
        self,
        payload: TMSWriteBackPayload,
        simulate_if_no_key: bool = True,
    ) -> TMSWriteBackResult:
        """Persist idempotency key and write resolved outcome to TMS exactly once."""
        idem_key = build_idempotency_key(
            awb=payload.awb,
            action=payload.action,
            target_date=payload.target_date,
            address=payload.corrected_address,
            pincode=payload.pincode,
            landmark=payload.landmark,
        )
        body = payload.model_dump(exclude_none=True)
        record, is_new = self.repo.create_or_get_idempotency_record(
            key=idem_key,
            awb=payload.awb,
            action=payload.action,
            payload=body,
        )

        # Already succeeded previously — NEVER double-reschedule.
        if not is_new and record["status"] == "succeeded":
            return TMSWriteBackResult(
                idempotency_key=idem_key,
                status="deduplicated",
                attempts=record["attempts"],
                response=record.get("tms_response") or {"deduplicated": True},
            )

        if not self.api_key and simulate_if_no_key:
            sim_resp = {"simulated": True, "awb": payload.awb, "action": payload.action}
            self.repo.update_idempotency_record(idem_key, status="succeeded", attempts=1, tms_response=sim_resp)
            return TMSWriteBackResult(
                idempotency_key=idem_key,
                status="simulated",
                attempts=1,
                response=sim_resp,
            )

        try:
            resp_data, attempts = await self._request(
                method="POST",
                path=f"/v1/shipments/{payload.awb}/ndr/resolve",
                json_body=body,
                extra_headers={"Idempotency-Key": idem_key},
            )
            self.repo.update_idempotency_record(idem_key, status="succeeded", attempts=attempts, tms_response=resp_data)
            return TMSWriteBackResult(
                idempotency_key=idem_key,
                status="succeeded",
                attempts=attempts,
                response=resp_data,
            )
        except Exception as exc:
            attempts = record["attempts"] + self.max_retries + 1
            self.repo.update_idempotency_record(
                idem_key,
                status="failed",
                attempts=attempts,
                tms_response={"error": str(exc)},
            )
            logger.warning("TMS write-back failed for AWB=%s key=%s: %s", payload.awb, idem_key, exc)
            return TMSWriteBackResult(
                idempotency_key=idem_key,
                status="failed",
                attempts=attempts,
                error=str(exc),
            )
