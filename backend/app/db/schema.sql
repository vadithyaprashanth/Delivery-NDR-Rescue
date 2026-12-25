-- Dellivery NDR Rescue - SQLite Schema (Single Source of Truth)
-- Uses WAL mode and foreign keys configured at connection time.

-- G2: Per-brand configuration
CREATE TABLE IF NOT EXISTS brand_configs (
    brand_id            TEXT PRIMARY KEY,
    brand_name          TEXT NOT NULL,
    tone                TEXT NOT NULL DEFAULT 'friendly_concise', -- friendly_concise | formal | empathetic
    allowed_actions     TEXT NOT NULL DEFAULT '["reattempt","address_update","switch_prepaid","rto_confirm"]',
    supported_languages TEXT NOT NULL DEFAULT '["en","hi","hinglish","ta"]',
    updated_at          TEXT NOT NULL DEFAULT (datetime('now'))
);

-- NDR shipments ingested from TMS
CREATE TABLE IF NOT EXISTS shipments (
    awb                 TEXT PRIMARY KEY,
    brand_id            TEXT REFERENCES brand_configs(brand_id),
    order_id            TEXT,
    customer_name_enc   TEXT,                   -- Raw PII kept only for TMS write-back restore
    phone_enc           TEXT,                   -- Raw PII kept only for TMS write-back restore
    email_enc           TEXT,
    address_enc         TEXT,
    pincode             TEXT,
    cod_amount          REAL DEFAULT 0,
    failure_reason      TEXT NOT NULL,          -- unreachable | wrong_address | not_ordered | refused | other
    attempt_number      INTEGER DEFAULT 1,
    status              TEXT NOT NULL DEFAULT 'pending',
        -- pending | contacted | awaiting_confirmation | rescued | rto_confirmed | opted_out | human_takeover
    detected_language   TEXT DEFAULT 'en',      -- en | hi | hinglish | ta
    resolved_action     TEXT,                   -- reattempt_scheduled | address_updated | rto_confirmed | switch_prepaid
    tms_synced          INTEGER NOT NULL DEFAULT 0,
    created_at          TEXT NOT NULL DEFAULT (datetime('now')),
    first_contacted_at  TEXT,
    resolved_at         TEXT
);

CREATE INDEX IF NOT EXISTS idx_shipments_status ON shipments(status);
CREATE INDEX IF NOT EXISTS idx_shipments_reason ON shipments(failure_reason);
CREATE INDEX IF NOT EXISTS idx_shipments_language ON shipments(detected_language);

-- Conversations (1 active thread per AWB)
CREATE TABLE IF NOT EXISTS conversations (
    id                  TEXT PRIMARY KEY,       -- UUID
    awb                 TEXT NOT NULL REFERENCES shipments(awb),
    tms_api_key_hash    TEXT,                   -- SHA-256 hash only (never plaintext secret)
    state               TEXT NOT NULL DEFAULT 'open',
        -- open | awaiting_confirmation | confirmed | closed | opted_out
    human_takeover      INTEGER NOT NULL DEFAULT 0,
    reminder_sent       INTEGER NOT NULL DEFAULT 0, -- Hard cap: max 1 reminder
    pending_outcome_json TEXT,                  -- Structured proposal waiting for customer confirmation
    pii_vault_json      TEXT NOT NULL DEFAULT '{}', -- Token -> original value map for TMS restore
    language            TEXT NOT NULL DEFAULT 'en',
    turn_count          INTEGER NOT NULL DEFAULT 0,
    created_at          TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at          TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_conversations_awb ON conversations(awb);

-- Messages (WhatsApp-style thread)
CREATE TABLE IF NOT EXISTS messages (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id     TEXT NOT NULL REFERENCES conversations(id),
    role                TEXT NOT NULL,          -- customer | assistant | ops_agent | system
    text_masked         TEXT NOT NULL,          -- PII-safe text (used for LLM context & logs)
    text_display        TEXT NOT NULL,          -- Display text shown in chat simulator/UI
    language            TEXT,
    is_reminder         INTEGER NOT NULL DEFAULT 0,
    created_at          TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages(conversation_id);

-- M2: Idempotency ledger for TMS write-backs
CREATE TABLE IF NOT EXISTS idempotency_keys (
    idempotency_key     TEXT PRIMARY KEY,       -- sha256(awb + action + target_date + address_hash)
    awb                 TEXT NOT NULL REFERENCES shipments(awb),
    action              TEXT NOT NULL,
    payload_json        TEXT NOT NULL,
    status              TEXT NOT NULL DEFAULT 'in_flight', -- in_flight | succeeded | failed
    tms_response_json   TEXT,
    attempts            INTEGER NOT NULL DEFAULT 0,
    created_at          TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at          TEXT NOT NULL DEFAULT (datetime('now'))
);

-- M4: Immutable per-shipment event timeline (append-only)
CREATE TABLE IF NOT EXISTS event_timeline (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    awb                 TEXT NOT NULL REFERENCES shipments(awb),
    conversation_id     TEXT REFERENCES conversations(id),
    event_type          TEXT NOT NULL,
        -- ndr_received | message_sent | customer_reply | pii_masked | opt_out
        -- guardrail_blocked | reminder_sent | outcome_proposed | outcome_confirmed
        -- tms_writeback_attempt | tms_writeback_succeeded | tms_writeback_failed
        -- human_takeover_enabled | human_takeover_disabled | ops_reply
    actor               TEXT NOT NULL,          -- system | ai_agent | customer | ops_agent
    summary             TEXT NOT NULL,          -- Always PII-masked
    metadata_json       TEXT NOT NULL DEFAULT '{}',
    created_at          TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_timeline_awb ON event_timeline(awb, id);
