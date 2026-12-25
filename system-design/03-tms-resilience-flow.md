# 03 — Resilient TMS Client Flow (M2)

```mermaid
flowchart TD
    Start["TMS Write-back Request\n(awb, action, target_date, address, pincode)"] --> Key["Compute deterministic key:\nsha256(awb + action + target_date + address_hash)"]
    Key --> Ledger{"Key exists in\nidempotency_keys\nwith status='succeeded'?"}
    Ledger -- Yes --> Dedup["Return 'deduplicated'\n(NEVER double-reschedule)"]
    Ledger -- No --> Insert["Insert/claim row (status='in_flight')"]
    Insert --> RL["SlidingWindowRateLimiter.acquire()\n(≤ 25 req/min, safe under 30/min limit)"]
    RL --> Send["HTTP POST /v1/shipments/{awb}/ndr/resolve\nHeader: Idempotency-Key"]
    Send --> Check{"HTTP Status"}
    Check -- "2xx" --> SaveOK["Update ledger status='succeeded'\nLog tms_writeback_succeeded"]
    Check -- "429 / 5xx / Timeout" --> Retry{"attempts < max_retries?"}
    Retry -- Yes --> Backoff["Exponential Backoff + Full Jitter"]
    Backoff --> RL
    Retry -- No --> SaveFail["Update ledger status='failed'\nLog tms_writeback_failed"]
```
