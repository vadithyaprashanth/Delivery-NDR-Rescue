"""Typed SQLite repository for shipments, conversations, messages, timeline, idempotency, and brands."""

import hashlib
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.db.database import get_conn


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def hash_secret(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


class Repository:
    """Thin data-access layer keeping SQL centralized and easy to inspect."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self.db_path = db_path

    # ── Brand Configs (G2) ────────────────────────────────────────────────
    def list_brands(self) -> List[Dict[str, Any]]:
        with get_conn(self.db_path) as conn:
            rows = conn.execute("SELECT * FROM brand_configs ORDER BY brand_name").fetchall()
        return [self._row_to_brand(r) for r in rows]

    def get_brand(self, brand_id: Optional[str]) -> Dict[str, Any]:
        target = brand_id or "default"
        with get_conn(self.db_path) as conn:
            row = conn.execute("SELECT * FROM brand_configs WHERE brand_id = ?", (target,)).fetchone()
            if not row:
                row = conn.execute("SELECT * FROM brand_configs WHERE brand_id = 'default'").fetchone()
        if not row:
            return {
                "brand_id": "default",
                "brand_name": "Dellivery Partner Brand",
                "tone": "friendly_concise",
                "allowed_actions": ["reattempt", "address_update", "switch_prepaid", "rto_confirm"],
                "supported_languages": ["en", "hi", "hinglish", "ta"],
            }
        return self._row_to_brand(row)

    def upsert_brand(
        self,
        brand_id: str,
        brand_name: str,
        tone: str,
        allowed_actions: List[str],
        supported_languages: List[str],
    ) -> Dict[str, Any]:
        with get_conn(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO brand_configs (brand_id, brand_name, tone, allowed_actions, supported_languages, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(brand_id) DO UPDATE SET
                    brand_name = excluded.brand_name,
                    tone = excluded.tone,
                    allowed_actions = excluded.allowed_actions,
                    supported_languages = excluded.supported_languages,
                    updated_at = excluded.updated_at
                """,
                (
                    brand_id,
                    brand_name,
                    tone,
                    json.dumps(allowed_actions),
                    json.dumps(supported_languages),
                    utc_now_iso(),
                ),
            )
        return self.get_brand(brand_id)

    @staticmethod
    def _row_to_brand(row: Any) -> Dict[str, Any]:
        return {
            "brand_id": row["brand_id"],
            "brand_name": row["brand_name"],
            "tone": row["tone"],
            "allowed_actions": json.loads(row["allowed_actions"]),
            "supported_languages": json.loads(row["supported_languages"]),
            "updated_at": row["updated_at"],
        }

    # ── Shipments ─────────────────────────────────────────────────────────
    def upsert_shipment(self, data: Dict[str, Any]) -> Dict[str, Any]:
        awb = str(data["awb"])
        brand_id = data.get("brand_id") or "default"
        with get_conn(self.db_path) as conn:
            # Ensure brand exists so FK passes
            conn.execute(
                """
                INSERT OR IGNORE INTO brand_configs (brand_id, brand_name)
                VALUES (?, ?)
                """,
                (brand_id, brand_id.replace("-", " ").title()),
            )
            conn.execute(
                """
                INSERT INTO shipments (
                    awb, brand_id, order_id, customer_name_enc, phone_enc, email_enc,
                    address_enc, pincode, cod_amount, failure_reason, attempt_number,
                    status, detected_language
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(awb) DO UPDATE SET
                    order_id = COALESCE(excluded.order_id, shipments.order_id),
                    customer_name_enc = COALESCE(excluded.customer_name_enc, shipments.customer_name_enc),
                    phone_enc = COALESCE(excluded.phone_enc, shipments.phone_enc),
                    email_enc = COALESCE(excluded.email_enc, shipments.email_enc),
                    address_enc = COALESCE(excluded.address_enc, shipments.address_enc),
                    pincode = COALESCE(excluded.pincode, shipments.pincode),
                    cod_amount = COALESCE(excluded.cod_amount, shipments.cod_amount),
                    failure_reason = excluded.failure_reason,
                    attempt_number = excluded.attempt_number
                """,
                (
                    awb,
                    brand_id,
                    data.get("order_id"),
                    data.get("customer_name"),
                    data.get("phone"),
                    data.get("email"),
                    data.get("address"),
                    data.get("pincode"),
                    float(data.get("cod_amount") or 0),
                    data.get("failure_reason") or "unreachable",
                    int(data.get("attempt_number") or 1),
                    data.get("status") or "pending",
                    data.get("detected_language") or "en",
                ),
            )
            row = conn.execute("SELECT * FROM shipments WHERE awb = ?", (awb,)).fetchone()
        return dict(row)

    def get_shipment(self, awb: str) -> Optional[Dict[str, Any]]:
        with get_conn(self.db_path) as conn:
            row = conn.execute("SELECT * FROM shipments WHERE awb = ?", (awb,)).fetchone()
        return dict(row) if row else None

    def update_shipment(self, awb: str, **fields: Any) -> Optional[Dict[str, Any]]:
        if not fields:
            return self.get_shipment(awb)
        allowed = {
            "status",
            "detected_language",
            "resolved_action",
            "tms_synced",
            "first_contacted_at",
            "resolved_at",
            "address_enc",
            "pincode",
        }
        filtered = {k: v for k, v in fields.items() if k in allowed}
        if not filtered:
            return self.get_shipment(awb)
        set_clause = ", ".join(f"{k} = ?" for k in filtered)
        values = list(filtered.values()) + [awb]
        with get_conn(self.db_path) as conn:
            conn.execute(f"UPDATE shipments SET {set_clause} WHERE awb = ?", values)
            row = conn.execute("SELECT * FROM shipments WHERE awb = ?", (awb,)).fetchone()
        return dict(row) if row else None

    def list_shipments(
        self,
        status: Optional[str] = None,
        reason: Optional[str] = None,
        language: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 200,
    ) -> List[Dict[str, Any]]:
        clauses: List[str] = []
        params: List[Any] = []
        if status and status != "all":
            clauses.append("s.status = ?")
            params.append(status)
        if reason and reason != "all":
            clauses.append("s.failure_reason = ?")
            params.append(reason)
        if language and language != "all":
            clauses.append("s.detected_language = ?")
            params.append(language)
        if search:
            clauses.append("(s.awb LIKE ? OR s.order_id LIKE ? OR s.pincode LIKE ?)")
            like = f"%{search.strip()}%"
            params.extend([like, like, like])
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"""
            SELECT
                s.*,
                c.id AS conversation_id,
                c.human_takeover AS human_takeover,
                c.state AS conversation_state,
                c.reminder_sent AS reminder_sent,
                b.brand_name AS brand_name
            FROM shipments s
            LEFT JOIN conversations c
                ON c.id = (
                    SELECT id FROM conversations
                    WHERE awb = s.awb
                    ORDER BY created_at DESC, rowid DESC
                    LIMIT 1
                )
            LEFT JOIN brand_configs b ON b.brand_id = s.brand_id
            {where}
            ORDER BY s.created_at DESC, s.awb ASC
            LIMIT ?
        """
        params.append(limit)
        with get_conn(self.db_path) as conn:
            rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    # ── Conversations ─────────────────────────────────────────────────────
    def create_conversation(
        self,
        awb: str,
        tms_api_key: Optional[str] = None,
        language: str = "en",
        pii_vault: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        conv_id = str(uuid.uuid4())
        now = utc_now_iso()
        with get_conn(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO conversations (
                    id, awb, tms_api_key_hash, state, language, pii_vault_json, created_at, updated_at
                ) VALUES (?, ?, ?, 'open', ?, ?, ?, ?)
                """,
                (conv_id, awb, hash_secret(tms_api_key), language, json.dumps(pii_vault or {}), now, now),
            )
            row = conn.execute("SELECT * FROM conversations WHERE id = ?", (conv_id,)).fetchone()
        return self._row_to_conv(row)

    def get_conversation(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        with get_conn(self.db_path) as conn:
            row = conn.execute("SELECT * FROM conversations WHERE id = ?", (conversation_id,)).fetchone()
        return self._row_to_conv(row) if row else None

    def get_latest_conversation_for_awb(self, awb: str) -> Optional[Dict[str, Any]]:
        with get_conn(self.db_path) as conn:
            row = conn.execute(
                "SELECT * FROM conversations WHERE awb = ? ORDER BY created_at DESC, rowid DESC LIMIT 1",
                (awb,),
            ).fetchone()
        return self._row_to_conv(row) if row else None

    def update_conversation(self, conversation_id: str, **fields: Any) -> Optional[Dict[str, Any]]:
        allowed = {
            "state",
            "human_takeover",
            "reminder_sent",
            "pending_outcome_json",
            "pii_vault_json",
            "language",
            "turn_count",
        }
        filtered = {k: v for k, v in fields.items() if k in allowed}
        filtered["updated_at"] = utc_now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in filtered)
        values = list(filtered.values()) + [conversation_id]
        with get_conn(self.db_path) as conn:
            conn.execute(f"UPDATE conversations SET {set_clause} WHERE id = ?", values)
            row = conn.execute("SELECT * FROM conversations WHERE id = ?", (conversation_id,)).fetchone()
        return self._row_to_conv(row) if row else None

    @staticmethod
    def _row_to_conv(row: Any) -> Dict[str, Any]:
        d = dict(row)
        d["pending_outcome"] = json.loads(d["pending_outcome_json"]) if d.get("pending_outcome_json") else None
        d["pii_vault"] = json.loads(d["pii_vault_json"]) if d.get("pii_vault_json") else {}
        return d

    # ── Messages ──────────────────────────────────────────────────────────
    def add_message(
        self,
        conversation_id: str,
        role: str,
        text_masked: str,
        text_display: Optional[str] = None,
        language: Optional[str] = None,
        is_reminder: bool = False,
    ) -> Dict[str, Any]:
        display = text_display if text_display is not None else text_masked
        with get_conn(self.db_path) as conn:
            cur = conn.execute(
                """
                INSERT INTO messages (conversation_id, role, text_masked, text_display, language, is_reminder, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (conversation_id, role, text_masked, display, language, 1 if is_reminder else 0, utc_now_iso()),
            )
            row = conn.execute("SELECT * FROM messages WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)

    def list_messages(self, conversation_id: str) -> List[Dict[str, Any]]:
        with get_conn(self.db_path) as conn:
            rows = conn.execute(
                "SELECT * FROM messages WHERE conversation_id = ? ORDER BY id ASC",
                (conversation_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    # ── Immutable Event Timeline (M4) ─────────────────────────────────────
    def append_event(
        self,
        awb: str,
        event_type: str,
        actor: str,
        summary: str,
        conversation_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        with get_conn(self.db_path) as conn:
            cur = conn.execute(
                """
                INSERT INTO event_timeline (awb, conversation_id, event_type, actor, summary, metadata_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (awb, conversation_id, event_type, actor, summary, json.dumps(metadata or {}), utc_now_iso()),
            )
            row = conn.execute("SELECT * FROM event_timeline WHERE id = ?", (cur.lastrowid,)).fetchone()
        return self._row_to_event(row)

    def list_events(self, awb: str) -> List[Dict[str, Any]]:
        with get_conn(self.db_path) as conn:
            rows = conn.execute(
                "SELECT * FROM event_timeline WHERE awb = ? ORDER BY id ASC",
                (awb,),
            ).fetchall()
        return [self._row_to_event(r) for r in rows]

    @staticmethod
    def _row_to_event(row: Any) -> Dict[str, Any]:
        d = dict(row)
        d["metadata"] = json.loads(d["metadata_json"]) if d.get("metadata_json") else {}
        return d

    # ── Idempotency Ledger (M2) ───────────────────────────────────────────
    def get_idempotency_record(self, key: str) -> Optional[Dict[str, Any]]:
        with get_conn(self.db_path) as conn:
            row = conn.execute("SELECT * FROM idempotency_keys WHERE idempotency_key = ?", (key,)).fetchone()
        if not row:
            return None
        d = dict(row)
        d["payload"] = json.loads(d["payload_json"])
        d["tms_response"] = json.loads(d["tms_response_json"]) if d.get("tms_response_json") else None
        return d

    def create_or_get_idempotency_record(
        self, key: str, awb: str, action: str, payload: Dict[str, Any]
    ) -> tuple[Dict[str, Any], bool]:
        """Returns (record, is_new). Atomic insert avoids duplicate concurrent write-backs."""
        now = utc_now_iso()
        with get_conn(self.db_path) as conn:
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO idempotency_keys (
                    idempotency_key, awb, action, payload_json, status, attempts, created_at, updated_at
                ) VALUES (?, ?, ?, ?, 'in_flight', 0, ?, ?)
                """,
                (key, awb, action, json.dumps(payload), now, now),
            )
            is_new = cur.rowcount == 1
            row = conn.execute("SELECT * FROM idempotency_keys WHERE idempotency_key = ?", (key,)).fetchone()
        d = dict(row)
        d["payload"] = json.loads(d["payload_json"])
        d["tms_response"] = json.loads(d["tms_response_json"]) if d.get("tms_response_json") else None
        return d, is_new

    def update_idempotency_record(
        self,
        key: str,
        status: str,
        attempts: int,
        tms_response: Optional[Dict[str, Any]] = None,
    ) -> None:
        with get_conn(self.db_path) as conn:
            conn.execute(
                """
                UPDATE idempotency_keys
                SET status = ?, attempts = ?, tms_response_json = ?, updated_at = ?
                WHERE idempotency_key = ?
                """,
                (status, attempts, json.dumps(tms_response) if tms_response is not None else None, utc_now_iso(), key),
            )
