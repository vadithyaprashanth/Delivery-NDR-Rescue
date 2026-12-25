"""Normalized Pydantic schemas for TMS sandbox requests and responses."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class NDREvent(BaseModel):
    """Normalized NDR shipment model mapped from varying mock TMS field names."""

    awb: str
    order_id: Optional[str] = None
    brand_id: str = "default"
    customer_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    pincode: Optional[str] = None
    cod_amount: float = 0.0
    failure_reason: str = "unreachable"
    attempt_number: int = 1
    raw: Dict[str, Any] = Field(default_factory=dict)


class TMSWriteBackPayload(BaseModel):
    """Structured outcome sent to the TMS sandbox."""

    awb: str
    action: str  # reattempt_scheduled | address_updated | rto_confirmed | switch_prepaid
    target_date: Optional[str] = None
    slot: Optional[str] = None
    corrected_address: Optional[str] = None
    pincode: Optional[str] = None
    landmark: Optional[str] = None
    payment_mode: Optional[str] = None
    notes: Optional[str] = None


class TMSWriteBackResult(BaseModel):
    idempotency_key: str
    status: str  # succeeded | deduplicated | failed | simulated
    attempts: int
    response: Dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None


class PaginatedNDRResponse(BaseModel):
    items: List[NDREvent]
    pages_fetched: int
    total_fetched: int
