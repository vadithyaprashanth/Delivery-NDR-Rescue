"""Unit tests for RTO Risk Scoring and Fake-Order / Courier-Misreport Detector."""

from app.services.risk_service import compute_rto_risk, detect_courier_anomalies


def test_rto_risk_scoring_levels():
    low = compute_rto_risk({"failure_reason": "unreachable", "attempt_number": 1, "cod_amount": 499, "pincode": "560038"})
    high = compute_rto_risk({"failure_reason": "not_ordered", "attempt_number": 2, "cod_amount": 2500, "pincode": "560038"})
    assert low["level"] == "low"
    assert high["level"] == "high"
    assert high["score"] > low["score"]


def test_courier_anomaly_detection():
    shipments = [
        {"awb": "A1", "failure_reason": "refused", "resolved_action": "reattempt_scheduled", "attempt_number": 1, "cod_amount": 900, "pincode": "560038", "status": "rescued"},
        {"awb": "A2", "failure_reason": "refused", "attempt_number": 2, "cod_amount": 2500, "pincode": "560038", "status": "pending"},
    ]
    alerts = detect_courier_anomalies(shipments)
    codes = {a["code"] for a in alerts}
    assert "POSSIBLE_FAKE_NDR" in codes
    assert "HIGH_COD_REPEAT_FAIL" in codes
    assert "PINCODE_REFUSAL_SPIKE" in codes
