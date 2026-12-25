# Dellivery NDR Rescue

Multilingual AI agent, resilient TMS client, safety guardrails, and Operations Console for rescuing failed Cash-on-Delivery (NDR) shipments — built for **India AI Open Round 2**.

## Quick Start

### 1. Environment Setup
```bash
cp .env.example .env
# Add your GEMINI_API_KEY and TMS_API_KEY (optional for local offline demo)
```

Create a TMS sandbox tenant key (optional for live TMS sync):
```bash
curl -X POST https://d1koyi9gmfyw6w.cloudfront.net/v1/sandbox/tenants \
  -H "Content-Type: application/json" \
  -d '{"name":"dellivery-ndr-pilot"}'
```

### 2. Backend (FastAPI + SQLite)
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
Health check: `http://localhost:8000/health`  
API docs (Swagger): `http://localhost:8000/docs`

### 3. Frontend (React + Vite + Tailwind)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` — switch between **Ops Console** and **Chat Simulator**.

### 4. Tests & Eval Harness
```bash
cd backend
pytest -q

# From repo root:
python eval/run_eval.py
# Or with the 300-conversation pilot pack:
python eval/run_eval.py --input path/to/sample_conversations.json
```

---

## Test Credentials (Ops Console Demo)
- **Email:** `ops@dellivery.in`
- **Password:** `dellivery-demo-2026`

---

## Automated Evaluation Hooks (`ENABLE_EVAL_HOOKS=true`)
1. `POST /api/eval/conversations`
   - Request: `{"awb": "...", "tms_api_key": "..."}`
   - Response: `{"conversation_id": "...", "messages": [{"text": "..."}]}`
2. `POST /api/eval/conversations/{id}/messages`
   - Request: `{"text": "..."}`
   - Response: `{"messages": [{"text": "..."}]}`

Both execute synchronously (safety/PII checks → agent turn → idempotent TMS write-back when confirmed).

---

## Feature Status Table

| ID | Feature | Status | Location |
| --- | --- | --- | --- |
| M1 | Discovery Note (≤2 pages) | Done | `docs/discovery.md` |
| M2 | Resilient TMS Client (rate limit <30/min, backoff+jitter, pagination, SHA-256 idempotency) | Done | `backend/app/tms/` |
| M3 | Multilingual Agent (en, hi, hinglish, ta), confirmation loop, 1-reminder cap, polite close | Done | `backend/app/agent/` |
| M4 | TMS Write-back & Immutable Per-AWB Timeline | Done | `backend/app/services/conversation_service.py` |
| M5 | Ops Console (filters, WhatsApp thread, timeline, Human Takeover, KPI cards) | Done | `frontend/src/pages/OpsConsole.jsx` |
| M6 | Safety & Guardrails (PII mask/restore vault, refund/discount block, hard `STOP` check) | Done | `backend/app/guardrails/` |
| Eval | `/api/eval/conversations` hooks guarded by `ENABLE_EVAL_HOOKS` | Done | `backend/app/api/eval_hooks.py` |
| G1 | Eval harness + ₹ cost per rescued shipment | Done | `eval/run_eval.py` |
| G2 | Per-brand config (tone, allowed actions, languages) | Done | `backend/app/api/brands.py`, `BrandConfigModal.jsx` |
| Bonus | Pincode serviceability check + native Hindi/Tamil replies | Done | `backend/app/agent/pincode.py`, `prompts.py` |
| Docs | `system-design/` Mermaid diagrams | Done | `system-design/README.md` |

---

## Documentation
- [Discovery Note](./docs/discovery.md)
- [Architecture & Trade-offs](./ARCHITECTURE.md)
- [System Design Diagrams](./system-design/README.md)

## AI Usage Log
- Architecture blueprint, FastAPI/React scaffolding, unit test stubs, and Mermaid diagrams were co-authored with an AI coding assistant and reviewed module by module for readability, guardrail correctness, and walkthrough readiness.
