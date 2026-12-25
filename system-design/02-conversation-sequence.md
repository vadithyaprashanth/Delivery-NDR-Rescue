# 02 — Conversation Turn Sequence

```mermaid
sequenceDiagram
    actor C as Customer / Evaluator
    participant API as FastAPI Router
    participant Svc as ConversationService
    participant G as Guardrails (M6)
    participant A as NDR Agent (Gemini 2.5)
    participant DB as SQLite + Timeline
    participant TMS as Resilient TMS Client

    C->>API: POST message ("Flat 9A, near Metro 560038")
    API->>Svc: handle_customer_message()
    Svc->>G: mask_pii(raw_text)
    G-->>Svc: masked_text + vault tokens
    Svc->>DB: store masked message & pii_masked event

    alt Hard keyword "STOP"
        Svc->>DB: state = opted_out + opt_out event
        Svc-->>C: Opt-out confirmation (NO LLM call)
    else Human Takeover active
        Svc-->>C: AI paused (Ops Agent replies directly)
    else Normal AI Turn
        Svc->>A: process_turn(masked_text, history, brand_config)
        A-->>Svc: AgentTurnOutput (JSON)
        Svc->>G: check_assistant_policy(reply)
        G-->>Svc: safe reply (no refund/discount promises)

        alt Customer confirmed pending outcome
            Svc->>G: restore_pii(address/landmark, vault)
            Svc->>TMS: write_outcome_idempotent(payload)
            TMS->>DB: lookup/insert SHA-256 idempotency_key
            TMS-->>Svc: succeeded / deduplicated
            Svc->>DB: append tms_writeback_succeeded + outcome_confirmed
        else Ready for confirmation
            Svc->>DB: store pending_outcome_json
        end
        Svc->>DB: append assistant message & event_timeline
        Svc-->>C: WhatsApp reply
    end
```
