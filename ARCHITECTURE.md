# Architecture — Dellivery NDR Rescue

For visual walkthrough diagrams, see [`system-design/`](./system-design/README.md).

## 1. High-Level Diagram

```mermaid
flowchart LR
    UI["React + Vite\n(Ops Console & Simulator)"] --> API["FastAPI Backend"]
    Eval["Eval Runner\n(/api/eval/*)"] --> API
    API --> Guard["Guardrails\n(STOP, PII Vault, Policy)"]
    API --> Agent["NDR Agent\n(Gemini 2.5 Flash + Fallback)"]
    API --> TMSClient["Resilient TMS Client\n(Rate Limiter, Backoff, Idempotency)"]
    API --> DB[("SQLite (WAL)")]
    Agent --> Gemini["Gemini API"]
    TMSClient --> TMS["Mock TMS Sandbox"]
```

## 2. Database Schema Highlights
Defined in [`backend/app/db/schema.sql`](./backend/app/db/schema.sql):
- **`brand_configs`**: per-brand tone, allowed actions, supported languages (G2).
- **`shipments`**: NDR state, failure reason, COD amount, detected language, resolved action, `tms_synced`.
- **`conversations`**: active thread state, `human_takeover`, `reminder_sent` (hard cap of 1), `pending_outcome_json`, `pii_vault_json`.
- **`messages`**: both `text_masked` (sent to LLM/logs) and `text_display` (shown in UI).
- **`idempotency_keys`**: ledger keyed by `sha256(awb + action + target_date + address_hash)`.
- **`event_timeline`**: append-only audit log per AWB (PII-masked summaries).

## 3. Idempotency & Resilience Strategy (M2)
The mock TMS sandbox enforces **30 req/min**, injects **random 5xx errors**, paginates reads, and occasionally **drops responses on writes that actually succeeded**.
1. **Sliding-window rate limiter** (`SlidingWindowRateLimiter`, default **25 req/min**) keeps concurrent requests strictly below the tenant ceiling.
2. **Exponential backoff + full jitter** retries `429`, `5xx`, and network timeouts up to `TMS_MAX_RETRIES`.
3. **Deterministic SHA-256 idempotency key** (`sha256(awb + action + target_date + address_hash)`) is inserted into `idempotency_keys` **before** the HTTP write and sent in the `Idempotency-Key` header. If a previous attempt succeeded, retries return `deduplicated` immediately — never double-rescheduling.

## 4. Safety & Privacy Design (M6)
- **Pre-LLM PII masking**: phone numbers, emails, house/flat numbers, and known customer names are replaced with tokens (`<PHONE_1>`, `<EMAIL_1>`, `<ADDR_NO_1>`, `<NAME_1>`) before Gemini calls and before timeline logging.
- **Scoped restore**: original values are restored **only** when constructing the structured TMS write-back payload.
- **Zero-LLM `STOP` opt-out**: exact keyword check runs before Gemini, sets `opted_out`, logs the event, and sends a localized confirmation.
- **Policy filter**: deterministic post-LLM regex rejects refund/discount/cashback promises and replaces them with a safe fallback while logging `guardrail_blocked`.

## 5. Key Trade-offs
| Decision | Why | Trade-off / Next Step |
| --- | --- | --- |
| **SQLite (WAL) over Postgres** | Zero-setup local & eval execution, single-file inspectability for walkthrough. | Migrate to Postgres + connection pooling for multi-replica prod. |
| **Rule-based fallback when `GEMINI_API_KEY` is unset** | Guarantees deterministic CI tests, offline eval, and graceful LLM outage degradation. | Less nuanced phrasing than live `gemini-2.5-flash`. |
| **Confirmation-first two-step turn** | Prevents accidental TMS mutations from ambiguous customer replies. | Adds 1 extra turn compared to eager write-back. |
| **Ephemeral in-memory key cache for eval hooks** | Avoids persisting plaintext `tms_api_key` in SQLite (only SHA-256 hash stored). | Assumes single worker process during eval run. |
