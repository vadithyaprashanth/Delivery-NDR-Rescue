"""RTO Risk Scoring & Fake-Order / Courier-Misreport Detector.

Gives Ops teams transparent, deterministic prioritization before spending
calling or re-attempt budget on every NDR shipment.
"""

from collections import Counter
from typing import Any, Dict, List

from app.agent.pincode import check_serviceability


def compute_rto_risk(shipment: Dict[str, Any]) -> Dict[str, Any]:
    """Compute a 0-100 RTO risk score and human-readable reasons for one shipment."""
    score = 0
    reasons: List[str] = []

    reason = (shipment.get("failure_reason") or "unreachable").lower()
    reason_weights = {
        "not_ordered": (35, "Customer marked not ordered"),
        "refused": (30, "Delivery refused at doorstep"),
        "wrong_address": (18, "Incomplete / wrong address"),
        "unreachable": (12, "Phone unreachable"),
    }
    w, label = reason_weights.get(reason, (10, "Other NDR failure"))
    score += w
    reasons.append(label)

    attempts = int(shipment.get("attempt_number") or 1)
    if attempts >= 3:
        score += 35
        reasons.append(f"Attempt #{attempts} (final warning)")
    elif attempts == 2:
        score += 20
        reasons.append("Attempt #2 (elevated RTO risk)")

    cod = float(shipment.get("cod_amount") or 0)
    if cod >= 2000:
        score += 20
        reasons.append(f"High COD exposure (₹{cod:.0f})")
    elif cod >= 1000:
        score += 10
        reasons.append(f"Moderate COD value (₹{cod:.0f})")

    pincode = shipment.get("pincode")
    if pincode:
        pin_check = check_serviceability(pincode)
        if not pin_check.is_serviceable:
            score += 15
            reasons.append(f"Non-serviceable pincode ({pincode})")

    score = max(0, min(100, score))
    if score >= 65:
        level = "high"
    elif score >= 40:
        level = "medium"
    else:
        level = "low"

    return {
        "score": score,
        "level": level,
        "reasons": reasons,
    }


def detect_courier_anomalies(shipments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Flag potential fake NDR attempts, courier misreports, and pincode refusal spikes."""
    alerts: List[Dict[str, Any]] = []

    # 1. Possible courier misreport: rider marked refused/not_ordered,
    #    yet customer actively rescued / asked for re-attempt or address fix.
    for s in shipments:
        reason = (s.get("failure_reason") or "").lower()
        action = (s.get("resolved_action") or "").lower()
        if reason in ("refused", "not_ordered") and action in (
            "reattempt_scheduled",
            "address_updated",
            "switch_prepaid",
        ):
            alerts.append(
                {
                    "awb": s["awb"],
                    "code": "POSSIBLE_FAKE_NDR",
                    "severity": "high",
                    "title": f"Possible fake NDR on {s['awb']}",
                    "detail": (
                        f"Courier logged '{reason.replace('_', ' ')}', but customer confirmed "
                        f"'{action.replace('_', ' ')}' — audit rider call logs."
                    ),
                }
            )

    # 2. High-COD repeat failure alert (worth immediate Ops attention)
    for s in shipments:
        attempts = int(s.get("attempt_number") or 1)
        cod = float(s.get("cod_amount") or 0)
        if attempts >= 2 and cod >= 2000 and s.get("status") not in ("rescued", "rto_confirmed", "opted_out"):
            alerts.append(
                {
                    "awb": s["awb"],
                    "code": "HIGH_COD_REPEAT_FAIL",
                    "severity": "medium",
                    "title": f"High-value repeat fail: {s['awb']} (₹{cod:.0f})",
                    "detail": f"Attempt #{attempts} still unresolved — consider priority human takeover.",
                }
            )

    # 3. Pincode refusal / not-ordered spike
    bad_reasons = [s for s in shipments if (s.get("failure_reason") or "").lower() in ("refused", "not_ordered")]
    pin_counts = Counter(s.get("pincode") for s in bad_reasons if s.get("pincode"))
    for pin, count in pin_counts.items():
        if count >= 2:
            alerts.append(
                {
                    "awb": None,
                    "code": "PINCODE_REFUSAL_SPIKE",
                    "severity": "medium",
                    "title": f"Pincode {pin} spike ({count} refusals/not-ordered)",
                    "detail": "Clustered refusal pattern detected — review delivery hub or switch pincode to prepaid-only.",
                }
            )

    # 4. Non-serviceable pincode alert
    for s in shipments:
        pin = s.get("pincode")
        if pin and not check_serviceability(pin).is_serviceable:
            alerts.append(
                {
                    "awb": s["awb"],
                    "code": "UNSERVICEABLE_PINCODE",
                    "severity": "high",
                    "title": f"Unserviceable pincode on {s['awb']} ({pin})",
                    "detail": "Request alternate serviceable address or confirm early RTO to save reverse freight.",
                }
            )

    return alerts
