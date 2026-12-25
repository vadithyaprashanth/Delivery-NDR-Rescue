"""Unit tests for M2 deterministic idempotency keys and deduplicated write-backs."""

import pytest

from app.db.database import init_db
from app.db.repository import Repository
from app.tms.client import ResilientTMSClient
from app.tms.idempotency import build_idempotency_key
from app.tms.schemas import TMSWriteBackPayload


def test_idempotency_key_is_deterministic_and_normalized():
    k1 = build_idempotency_key("DEL123", "address_updated", "2026-12-26", "Flat 4B,  Indiranagar", "560038")
    k2 = build_idempotency_key("del123", "ADDRESS_UPDATED", "2026-12-26", "flat 4b, indiranagar", "560038")
    k3 = build_idempotency_key("DEL123", "address_updated", "2026-12-27", "Flat 4B, Indiranagar", "560038")
    assert k1 == k2
    assert k1 != k3


@pytest.mark.asyncio
async def test_duplicate_writeback_is_deduplicated(tmp_path):
    db_file = tmp_path / "test_idem.db"
    init_db(db_file)
    repo = Repository(db_file)
    repo.upsert_shipment({"awb": "DEL999", "failure_reason": "unreachable"})

    client = ResilientTMSClient(api_key="", repo=repo)
    payload = TMSWriteBackPayload(
        awb="DEL999",
        action="reattempt_scheduled",
        target_date="2026-12-26",
        slot="evening",
    )
    first = await client.write_outcome_idempotent(payload, simulate_if_no_key=True)
    second = await client.write_outcome_idempotent(payload, simulate_if_no_key=True)

    assert first.status == "simulated"
    assert second.status == "deduplicated"
    assert first.idempotency_key == second.idempotency_key
