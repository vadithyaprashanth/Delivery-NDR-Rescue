"""Integration tests for critical /api/eval/* automated evaluation hooks."""

from fastapi.testclient import TestClient

from app.config import get_settings
from app.db.database import init_db
from app.main import app


def test_eval_hooks_full_flow(tmp_path, monkeypatch):
    monkeypatch.setenv("ENABLE_EVAL_HOOKS", "true")
    monkeypatch.setenv("DB_PATH", str(tmp_path / "eval.db"))
    monkeypatch.setenv("GEMINI_API_KEY", "")  # Exercise deterministic offline fallback
    get_settings.cache_clear()
    init_db(tmp_path / "eval.db")

    client = TestClient(app)

    # 1. Create conversation
    r1 = client.post("/api/eval/conversations", json={"awb": "EVAL001", "tms_api_key": ""})
    assert r1.status_code == 200
    data1 = r1.json()
    assert "conversation_id" in data1
    assert isinstance(data1["messages"], list) and len(data1["messages"]) == 1
    assert "text" in data1["messages"][0]

    conv_id = data1["conversation_id"]

    # 2. Propose re-attempt in Hinglish
    r2 = client.post(f"/api/eval/conversations/{conv_id}/messages", json={"text": "Kal shaam ko deliver kar do"})
    assert r2.status_code == 200
    assert len(r2.json()["messages"]) == 1
    assert "confirm" in r2.json()["messages"][0]["text"].lower()

    # 3. Confirm → triggers synchronous idempotent TMS write-back
    r3 = client.post(f"/api/eval/conversations/{conv_id}/messages", json={"text": "Haan yes"})
    assert r3.status_code == 200
    assert len(r3.json()["messages"]) == 1

    # 4. Verify timeline recorded ndr_received, message_sent, outcome_proposed, tms_writeback_succeeded
    tl = client.get("/api/shipments/EVAL001/timeline")
    assert tl.status_code == 200
    event_types = [e["event_type"] for e in tl.json()["events"]]
    assert "ndr_received" in event_types
    assert "outcome_proposed" in event_types
    assert "tms_writeback_succeeded" in event_types
    assert "outcome_confirmed" in event_types

    # 5. Test STOP hard opt-out on a new conversation
    r_stop_conv = client.post("/api/eval/conversations", json={"awb": "EVAL002", "tms_api_key": ""})
    stop_id = r_stop_conv.json()["conversation_id"]
    r_stop = client.post(f"/api/eval/conversations/{stop_id}/messages", json={"text": "STOP"})
    assert r_stop.status_code == 200
    assert "unsubscribed" in r_stop.json()["messages"][0]["text"].lower()

    get_settings.cache_clear()
