# Dellivery NDR Rescue

Multilingual AI agent, resilient TMS client, safety guardrails, RTO risk engine, and dark-theme Operations Console for rescuing failed Cash-on-Delivery (NDR) shipments — built for **India AI Open Round 2**.

> **Live Demo**
> - **Frontend (Vercel):** https://delivery-ndr-rescue-eight.vercel.app
> - **Backend API (Render):** https://delivery-ndr-rescue-f049.onrender.com (Health: `/health` · Swagger: `/docs`)
> - **Demo Login:** `ops@dellivery.in` / `dellivery-demo-2026`

---

## Screenshots & Product Walkthrough

### 1. Ops Console Login Gate
Secure entry to the Ops Console wired to `POST /api/auth/login` with pre-seeded demo credentials.

![Ops Console Login Gate](./docs/screenshots/01-login-gate.png)

### 2. Ops Console Dashboard (Dark Theme & RTO Risk Queue)
Shows live KPI cards (`Contacted`, `Resolved`, `Rescued %`, `Avg Time to Resolve`), NDR breakdown charts by failure reason and detected language, top bar actions (**Import CSV**, **ROI Calc**, **Brand Configs**, **Refresh**), and shipments automatically sorted by **RTO Risk Score (`0–100`)**.

![Ops Console Overview](./docs/screenshots/02-ops-console-overview.png)

### 3. Multilingual AI Outreach — Native Tamil Script (`DEL100203`)
Context-aware opening message sent in native Tamil script for a `refused` order, alongside the **PII View** toggle, single-reminder button, **AI Active (Take over)** switch, quick-reply chips, and the append-only **Immutable Timeline** (`Test Idempotency` + `JSON` export).

![Multilingual Tamil Script Chat](./docs/screenshots/05-tamil-multilingual-chat.png)

### 4. English NDR Thread & Immutable Audit Timeline (`DEL100201`)
Reason-aware English outreach (`unreachable`), live conversation controls, quick-reply chips for rapid testing, and every event logged immutably on the right.

![English NDR Chat and Timeline](./docs/screenshots/04-english-chat-timeline.png)

### 5. Interactive ROI & Unit Economics Simulator (CFO View)
Live business-case calculator comparing RTO savings (₹150–₹200 per rescued shipment) against Gemini 2.5 Flash inference cost (~₹0.13 per rescue) — illustrating **₹8.65L/month net savings (₹103.9L/year, ~1,346x ROI)** at 50,000 monthly COD orders.

![ROI & Unit Economics Simulator](./docs/screenshots/03-roi-calculator.png)

---

## Screenshots & Product Walkthrough

### 1. Ops Console Login Gate
Secure entry to the Ops Console wired to `POST /api/auth/login` with pre-seeded demo credentials.

![Ops Console Login Gate](./docs/screenshots/01-login-gate.png)

### 2. Ops Console Dashboard (Dark Theme & RTO Risk Queue)
Shows live KPI cards (`Contacted`, `Resolved`, `Rescued %`, `Avg Time to Resolve`), NDR breakdown charts by failure reason and detected language, top bar actions (**Import CSV**, **ROI Calc**, **Brand Configs**, **Refresh**), and shipments automatically sorted by **RTO Risk Score (`0–100`)**.

![Ops Console Overview](./docs/screenshots/02-ops-console-overview.png)

### 3. Multilingual AI Outreach — Native Tamil Script (`DEL100203`)
Context-aware opening message sent in native Tamil script for a `refused` order, alongside the **PII View** toggle, single-reminder button, **AI Active (Take over)** switch, quick-reply chips, and the append-only **Immutable Timeline** (`Test Idempotency` + `JSON` export).

![Multilingual Tamil Script Chat](./docs/screenshots/05-tamil-multilingual-chat.png)

### 4. English NDR Thread & Immutable Audit Timeline (`DEL100201`)
Reason-aware English outreach (`unreachable`), live conversation controls, quick-reply chips for rapid testing, and every event logged immutably on the right.

![English NDR Chat and Timeline](./docs/screenshots/04-english-chat-timeline.png)

### 5. Interactive ROI & Unit Economics Simulator (CFO View)
Live business-case calculator comparing RTO savings (₹150–₹200 per rescued shipment) against Gemini 2.5 Flash inference cost (~₹0.13 per rescue) — illustrating **₹8.65L/month net savings (₹103.9L/year, ~1,346x ROI)** at 50,000 monthly COD orders.

![ROI & Unit Economics Simulator](./docs/screenshots/03-roi-calculator.png)

---

## How the System Works (Visual Overview)

### 0. Complete Codebase & Module Architecture Map
Visual map connecting every frontend component (`OpsConsole.jsx`, `ChatThread.jsx`, `LoginGate.jsx`, `TimelinePanel.jsx`), backend router (`shipments.py`, `conversations.py`, `metrics.py`), resilience module (`rate_limiter.py`, `retry.py`, `idempotency.py`), guardrail (`opt_out.py`, `pii.py`, `policy.py`), and Gemini agent engine.

![Module Architecture Map](./docs/screenshots/06-module-architecture-map.jpg)

### 1. High-Level Architecture
```mermaid
flowchart LR
    subgraph UI["Frontend — React + Vite + Tailwind (Vercel)"]
        Login["Login Gate"]
        Ops["Ops Console\n(Risk Queue, Metrics, Charts,\nAnomaly Radar, ROI Calc)"]
        Sim["WhatsApp Chat Simulator\n(en / hi / hinglish / ta)"]
    end

    Eval["Automated Grader\n(/api/eval/conversations)"]

    subgraph BE["Backend — FastAPI (Render)"]
        API["REST Routers\n(auth, shipments, conversations,\nmetrics, brands, eval_hooks)"]
        Svc["ConversationService\n(Turn Orchestrator)"]
        Risk["Risk & Anomaly Engine\n(0–100 Score, Fake-NDR Radar)"]
        Guard["Guardrails (M6)\nSTOP Check · PII Vault · Policy Filter"]
        Agent["NDR Agent (M3)\nGemini 2.5 Flash + Fallback"]
        TMS["Resilient TMS Client (M2)\nRate Limit · Backoff · SHA-256 Key"]
    end

    DB[("SQLite (WAL Mode)\nshipments, conversations,\nmessages, timeline, idempotency")]
    Gemini["Gemini 2.5 Flash"]
    Sandbox["Mock TMS Sandbox"]

    Login --> Ops
    Ops --> API
    Sim --> API
    Eval --> API
    API --> Svc
    API --> Risk
    Svc --> Guard
    Svc --> Agent
    Svc --> TMS
    Svc --> DB
    Agent --> Gemini
    TMS --> DB
    TMS --> Sandbox
```

### 2. End-to-End Message & Safety Flow
```mermaid
sequenceDiagram
    actor C as Customer / Evaluator
    participant API as FastAPI
    participant G as Guardrails (M6)
    participant A as NDR Agent (Gemini)
    participant DB as SQLite + Timeline
    participant TMS as Resilient TMS Client

    C->>API: Send message ("Flat 9A, 9876543210, 560038")
    API->>G: mask_pii(raw_text)
    G-->>API: "<ADDR_NO_1>, <PHONE_1>, 560038" + vault
    API->>DB: Save masked message & pii_masked event

    alt Customer sent "STOP"
        API->>DB: status = opted_out (NO LLM call)
        API-->>C: Localized opt-out confirmation
    else Human Takeover ON
        API-->>C: AI paused (Ops agent replies directly)
    else Normal AI Turn
        API->>A: Structured JSON turn (masked text only)
        A-->>API: reply + detected_language + extracted outcome
        API->>G: Block refund/discount promises
        alt Customer confirmed outcome
            API->>G: restore_pii(address, vault)
            API->>TMS: SHA-256 idempotent write-back
            TMS-->>API: succeeded / deduplicated
            API->>DB: Log tms_writeback_succeeded + outcome_confirmed
        end
        API-->>C: WhatsApp reply
    end
```

### 3. Resilient TMS Write-Back Flow (M2)
```mermaid
flowchart TD
    A["Write-back Request"] --> B["sha256(awb + action + target_date + address_hash)"]
    B --> C{"Already 'succeeded'\nin idempotency_keys?"}
    C -- Yes --> D["Return 'deduplicated'\n(NEVER double-reschedule)"]
    C -- No --> E["Sliding-Window Rate Limiter\n(≤ 25 req/min)"]
    E --> F["POST /v1/shipments/{awb}/ndr/resolve\nHeader: Idempotency-Key"]
    F -- "2xx" --> G["Mark 'succeeded' + Timeline"]
    F -- "429 / 5xx / Timeout" --> H["Exponential Backoff + Full Jitter"]
    H --> E
```

More detailed diagrams live in [`system-design/`](./system-design/README.md) (including state machine and full ER diagram).

---

## Step-by-Step Testing & Demo Procedure

Use this exact flow for testing locally or presenting your 20-minute walkthrough:

1. **Sign In:** Open the Ops Console and log in with `ops@dellivery.in` / `dellivery-demo-2026`.
2. **Import Test CSV:** Click **Import CSV** in the top bar and select [`data/sample_ndr_import.csv`](./data/sample_ndr_import.csv) (10 realistic NDRs across English, Hindi, Hinglish, and Tamil).
3. **Inspect Risk Priority & Anomaly Radar:**
   - Notice the queue auto-sorts by **RTO Risk Score (`0–100`)** — high-COD repeat failures (`DEL200109`, `DEL200102`) float to the top.
   - Expand the **Fraud & Courier-Misreport Radar** banner to see:
     - `PINCODE_REFUSAL_SPIKE` on pincode `560038`
     - `UNSERVICEABLE_PINCODE` on `DEL200108` (`999999`)
     - `HIGH_COD_REPEAT_FAIL` on repeat high-value orders
4. **Run a Multilingual Rescue + PII Shield Demo:**
   - Select `DEL200102` (Hinglish) → click **Start AI Outreach**.
   - Click the quick-reply chip `"Flat 9A near Metro Gate 2, 560038"` (or type a message with a phone/email/flat number).
   - Click **PII View** in the chat header to toggle **LLM-Safe ON** — see `<ADDR_NO_1>` / `<PHONE_1>` highlighted (proving raw PII never reaches Gemini or logs).
   - Click **Yes confirm** → shipment flips to `rescued`, **Rescued %** & **Est. ₹175 RTO saved** update live.
5. **Prove Idempotency Live:**
   - In the **Immutable Timeline** panel, click **Test Idempotency** — verify the replay returns `deduplicated` with the exact same truncated `sha256` key.
   - Click **JSON** to export `audit-<AWB>.json`.
6. **Test Guardrails & Takeover:**
   - Send `STOP` on any thread → instant opt-out with **zero LLM call**.
   - Toggle **AI Active (Take over)** → AI pauses and quick-reply chips switch to Ops Agent replies.
   - Click **Reminder** twice → only the **first** reminder sends (hard cap of 1).
7. **Open ROI Calc (CFO View):**
   - Click **ROI Calc** and adjust sliders to show monthly net ₹ savings vs. Gemini inference cost (~₹0.13/rescue).
8. **Switch Theme & Simulator:** Toggle the Sun/Moon icon or open **Chat Simulator** to test any custom AWB, language, or failure reason.

---

## Local Setup

### 1. Environment
```bash
cp .env.example .env
# Add GEMINI_API_KEY (optional — deterministic fallback works offline)
```

### 2. Backend (FastAPI + SQLite)
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend (React + Vite + Tailwind)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### 4. Tests & Eval Harness
```bash
# Unit & integration tests (11 passing)
python -m pytest backend/tests -v

# Built-in multilingual smoke eval
python eval/run_eval.py

# Against the 300-conversation pilot dataset
python eval/run_eval.py --input path/to/sample_conversations.json
```

---

## Automated Evaluation Hooks (`ENABLE_EVAL_HOOKS=true`)
1. `POST /api/eval/conversations`
   - Request: `{"awb": "...", "tms_api_key": "..."}`
   - Response: `{"conversation_id": "...", "messages": [{"text": "..."}]}`
2. `POST /api/eval/conversations/{id}/messages`
   - Request: `{"text": "..."}`
   - Response: `{"messages": [{"text": "..."}]}`

---

## Feature Status Table

| ID | Feature | Status | Location |
| --- | --- | --- | --- |
| M1 | Discovery Note (≤2 pages) | Done | `docs/discovery.md` |
| M2 | Resilient TMS Client (rate limit <30/min, backoff+jitter, pagination, SHA-256 idempotency) | Done | `backend/app/tms/` |
| M3 | Multilingual Agent (`en`/`hi`/`hinglish`/`ta`), confirm-first, 1-reminder cap, polite close | Done | `backend/app/agent/` |
| M4 | TMS Write-back & Immutable Per-AWB Timeline | Done | `backend/app/services/conversation_service.py` |
| M5 | Ops Console (filters, WhatsApp thread, timeline, Human Takeover, KPIs, dark/light theme) | Done | `frontend/src/pages/OpsConsole.jsx` |
| M6 | Safety & Guardrails (PII vault, refund/discount block, hard `STOP` check) | Done | `backend/app/guardrails/` |
| Eval | `/api/eval/conversations` hooks guarded by `ENABLE_EVAL_HOOKS` | Done | `backend/app/api/eval_hooks.py` |
| G1 | Eval harness + ₹ cost per rescued shipment | Done | `eval/run_eval.py` |
| G2 | Per-brand config (tone, allowed actions, languages) | Done | `backend/app/api/brands.py`, `BrandConfigModal.jsx` |
| Bonus | Pincode serviceability + native Hindi/Tamil script replies | Done | `backend/app/agent/pincode.py` |
| Standout 1 | Login Gate wired to `/api/auth/login` | Done | `frontend/src/components/LoginGate.jsx` |
| Standout 2 | Live `LLM-Safe` PII Mask Toggle + Breakdown Charts + Audit JSON Export | Done | `ChatThread.jsx`, `BreakdownPanel.jsx`, `TimelinePanel.jsx` |
| Standout 3 | CSV Bulk NDR Import + Live Idempotency Replay Endpoint | Done | `backend/app/api/shipments.py`, `data/sample_ndr_import.csv` |
| Standout 4 | RTO Risk Scoring (`0–100`) & Priority Queue | Done | `backend/app/services/risk_service.py`, `ShipmentList.jsx` |
| Standout 5 | Interactive CFO ROI & Unit Economics Simulator | Done | `frontend/src/components/RoiCalculatorModal.jsx` |
| Standout 6 | Fake-Order & Courier-Misreport Anomaly Radar | Done | `backend/app/services/risk_service.py`, `AnomalyBanner.jsx` |

## Documentation
- [Discovery Note](./docs/discovery.md)
- [Architecture & Trade-offs](./ARCHITECTURE.md)
- [System Design Diagrams](./system-design/README.md)

## AI Usage Log
- Architecture blueprint, FastAPI/React scaffolding, unit tests, CSV test data, and Mermaid diagrams were co-authored with an AI coding assistant and verified end-to-end with pytest, live deployment on Render + Vercel, and interactive smoke tests.
