# 05 — Database ER Diagram

Matches `backend/app/db/schema.sql`.

```mermaid
erDiagram
    BRAND_CONFIGS ||--o{ SHIPMENTS : configures
    SHIPMENTS ||--o{ CONVERSATIONS : has
    SHIPMENTS ||--o{ IDEMPOTENCY_KEYS : deduplicates
    SHIPMENTS ||--o{ EVENT_TIMELINE : audits
    CONVERSATIONS ||--o{ MESSAGES : contains
    CONVERSATIONS ||--o{ EVENT_TIMELINE : emits

    BRAND_CONFIGS {
        text brand_id PK
        text brand_name
        text tone
        text allowed_actions
        text supported_languages
        text updated_at
    }

    SHIPMENTS {
        text awb PK
        text brand_id FK
        text order_id
        text pincode
        real cod_amount
        text failure_reason
        int attempt_number
        text status
        text detected_language
        text resolved_action
        int tms_synced
        text first_contacted_at
        text resolved_at
    }

    CONVERSATIONS {
        text id PK
        text awb FK
        text state
        int human_takeover
        int reminder_sent
        text pending_outcome_json
        text pii_vault_json
        text language
        int turn_count
    }

    MESSAGES {
        int id PK
        text conversation_id FK
        text role
        text text_masked
        text text_display
        text language
        int is_reminder
    }

    IDEMPOTENCY_KEYS {
        text idempotency_key PK
        text awb FK
        text action
        text status
        int attempts
    }

    EVENT_TIMELINE {
        int id PK
        text awb FK
        text conversation_id FK
        text event_type
        text actor
        text summary
        text metadata_json
        text created_at
    }
```
