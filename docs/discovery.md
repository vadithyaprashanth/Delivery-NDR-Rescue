# M1 — Discovery Note: Dellivery NDR Rescue

## 1. Problem & Business Context
Dellivery fulfills shipments for **~2,000 D2C brands**. Roughly **18% of Cash-on-Delivery (COD) orders fail on the first delivery attempt** (Non-Delivery Report / NDR). Every unrecovered shipment triggers a **Return-to-Origin (RTO)** costing **₹150–₹200** in reverse logistics, packaging damage, and tied-up inventory.

This document defines the product scope, users, baseline process, measurable success criteria, and operational risks for **Dellivery NDR Rescue** — an AI-powered, multilingual NDR resolution agent integrated directly with Dellivery's TMS and Operations Console.

---

## 2. Target Users & Needs

| User Group | Primary Pain Point | What Success Looks Like |
| --- | --- | --- |
| **Dellivery Ops Team** | Manually calls hundreds of failed deliveries daily; switches languages; lacks a single audit trail per AWB. | Exception-based Ops Console: AI resolves routine NDRs; humans step in only via one-click **Human Takeover** on edge cases. |
| **D2C Brands (2,000 tenants)** | High RTO erodes margins; inconsistent tone across brands; low visibility into why orders failed. | Lower RTO %, configurable brand tone/actions/languages, and structured resolution tags synced to the TMS. |
| **End Customers** | Unwanted daytime phone calls; language barriers; unclear rescheduling options when an attempt fails. | Fast WhatsApp-style resolution in their preferred language (English, Hindi, Hinglish, Tamil) with clear confirmation and zero spam. |

---

## 3. Today's Manual Calling Process
1. Courier marks an attempt failed in the TMS (`unreachable`, `wrong_address`, `not_ordered`, `refused`).
2. Ops team exports NDR batches to spreadsheets at the end of the day (hours of lag).
3. Agents dial customers manually from a call queue:
   - High non-answer rate (~50–60%).
   - Agents struggle when customers prefer Hindi, Hinglish, or Tamil.
   - Address corrections are typed into free-text notes with inconsistent pincodes or landmarks.
4. Agents manually update the TMS the next morning; duplicate reschedules or missed updates happen under peak volume.
5. No structured event timeline exists to audit opt-outs, customer confirmations, or who changed an address.

---

## 4. Measurable Success Metrics (KPIs)

| Metric | Definition | Baseline (Manual) | Pilot Target |
| --- | --- | --- | --- |
| **RTO Rate** | % of NDR COD orders returned to origin | ~18% first-attempt fail; high RTO conversion | Reduce RTO conversion by **≥ 25%** |
| **Re-attempt Success %** | % of NDRs rescued into a confirmed re-attempt, address fix, or prepaid switch | ~30–35% | **≥ 55%** of contacted NDRs |
| **Time to Resolve (TTR)** | Median elapsed time from `ndr_received` to TMS write-back confirmation | 12–24 hours | **< 15 minutes** (async chat) |
| **Write-back Integrity** | % of confirmed outcomes synced cleanly without duplicate reschedules | Manual errors | **100%** idempotent |
| **Cost per Rescued Shipment** | LLM + infra spend ÷ rescued orders | ~₹18–₹25 (agent calling) | **< ₹2** vs. ₹150–₹200 RTO saved |
| **Policy & Opt-out Compliance** | Unauthorized refund/discount promises; missed `STOP` opt-outs | Unmeasured | **0 violations** |

---

## 5. Scope vs. Non-Scope

### In Scope (MVP / Round 2 Pilot)
- **Resilient TMS integration**: sliding-window rate limiter (< 30 req/min), exponential backoff + jitter on 5xx/timeouts, paginated NDR ingestion, and SHA-256 idempotent write-backs.
- **Multilingual AI conversation agent** (English, Hindi script, Hinglish, Tamil script) using `gemini-2.5-flash` with structured JSON extraction.
- **Confirmation-first write-back** (`reattempt_scheduled`, `address_updated`, `switch_prepaid`, `rto_confirmed`) + pincode validation.
- **Single-reminder rule**: send at most one polite follow-up if the customer does not reply.
- **Safety & PII guardrails**: mask phone numbers, emails, house numbers, and names before LLM calls and logs; hard `STOP` opt-out without calling the LLM; block refund/discount promises.
- **Ops Console** with shipment filters, WhatsApp-style thread, immutable per-AWB timeline, live KPIs, Human Takeover toggle, and per-brand configs.
- **Automated eval hooks** (`/api/eval/conversations`) guarded by `ENABLE_EVAL_HOOKS=true`, plus offline eval harness (`eval/run_eval.py`).

### Non-Scope (Explicitly Deferred)
- Live WhatsApp Business API (BSP) webhook onboarding and template approval (simulated via web chat).
- Real payment gateway links/UPI intent settlement for COD-to-prepaid switches (records intent and confirms workflow).
- Multi-courier routing optimization or warehouse dispatch scheduling.
- Full RBAC/SSO enterprise identity management (lightweight demo login used for Ops Console).
- Voice/IVR calling fallback.

---

## 6. Operational Risks & Mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| **TMS 30 req/min limit & random 500s** | Dropped reads/writes or 429 throttling during NDR bursts | Strict sliding-window limiter (default 25 req/min) + exponential backoff with full jitter. |
| **Dropped responses on TMS writes that actually succeeded** | Double-rescheduling a shipment on retry | Deterministic `sha256(awb + action + target_date + address_hash)` idempotency key persisted in SQLite ledger before sending. |
| **PII leakage to external LLM or logs** | Privacy/regulatory exposure | Pre-LLM masking middleware (`<PHONE_1>`, `<EMAIL_1>`, `<ADDR_1>`, `<NAME_1>`); raw values stored only for TMS write-back restore. |
| **AI hallucinating refunds or discounts** | Financial loss and brand trust damage | Strict system prompt rules + deterministic post-LLM regex/policy filter that blocks prohibited promises and logs `guardrail_blocked`. |
| **Customer harassment / spam** | DND complaints and opt-outs | Hard `STOP` keyword check (bypasses LLM, immediate opt-out) + DB-enforced cap of **1 reminder** per conversation. |
| **Abusive / off-topic / high-stakes disputes** | Brand reputation risk | Polite auto-close on abuse; Ops team can toggle **Human Takeover** at any time to pause the AI and reply directly. |
