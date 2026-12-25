"""Live Ops Console KPI calculations (M5)."""

from datetime import datetime
from typing import Any, Dict, Optional

from app.db.database import get_conn
from pathlib import Path


def _parse_dt(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(value[:19], fmt)
        except ValueError:
            continue
    return None


def compute_metrics(db_path: Optional[Path] = None) -> Dict[str, Any]:
    """Compute live Contacted, Resolved, Rescued %, Avg Time to Resolve, and RTO savings."""
    with get_conn(db_path) as conn:
        rows = conn.execute(
            """
            SELECT status, first_contacted_at, resolved_at, resolved_action, failure_reason, detected_language
            FROM shipments
            """
        ).fetchall()

    total = len(rows)
    contacted = sum(1 for r in rows if r["status"] != "pending")
    rescued = sum(1 for r in rows if r["status"] == "rescued")
    rto_confirmed = sum(1 for r in rows if r["status"] == "rto_confirmed")
    opted_out = sum(1 for r in rows if r["status"] == "opted_out")
    human_takeover = sum(1 for r in rows if r["status"] == "human_takeover")
    resolved = rescued + rto_confirmed + opted_out

    rescued_pct = round((rescued / contacted) * 100, 1) if contacted else 0.0

    durations_min = []
    for r in rows:
        t0 = _parse_dt(r["first_contacted_at"])
        t1 = _parse_dt(r["resolved_at"])
        if t0 and t1 and t1 >= t0:
            durations_min.append((t1 - t0).total_seconds() / 60.0)
    avg_ttr_minutes = round(sum(durations_min) / len(durations_min), 1) if durations_min else 0.0

    by_reason: Dict[str, int] = {}
    by_language: Dict[str, int] = {}
    for r in rows:
        by_reason[r["failure_reason"]] = by_reason.get(r["failure_reason"], 0) + 1
        lang = r["detected_language"] or "en"
        by_language[lang] = by_language.get(lang, 0) + 1

    # Conservative RTO cost midpoint ₹175 saved per rescued shipment
    estimated_rto_saved_inr = rescued * 175

    return {
        "total_shipments": total,
        "contacted": contacted,
        "resolved": resolved,
        "rescued": rescued,
        "rto_confirmed": rto_confirmed,
        "opted_out": opted_out,
        "human_takeover": human_takeover,
        "rescued_pct": rescued_pct,
        "avg_ttr_minutes": avg_ttr_minutes,
        "estimated_rto_saved_inr": estimated_rto_saved_inr,
        "by_reason": by_reason,
        "by_language": by_language,
    }
