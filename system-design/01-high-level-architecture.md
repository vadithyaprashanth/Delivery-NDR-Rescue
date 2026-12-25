# 01 — High-Level Architecture

```mermaid
flowchart LR
    subgraph Client["Frontend (React + Vite + Tailwind)"]
        Ops["Ops Console Dashboard\n(Metrics, Filters, Timeline, Takeover)"]
        Sim["WhatsApp Chat Simulator\n(en / hi / hinglish / ta)"]
    end

    Eval["Automated Evaluator\n(/api/eval/conversations)"]

    subgraph API["Backend (FastAPI)"]
        Routers["API Routers\n(ops, eval_hooks, brands, auth)"]
        Service["ConversationService\n(Turn Orchestrator)"]
        Guard["Guardrails (M6)\nSTOP Check · PII Vault · Policy Filter"]
        Agent["NDR Agent Engine (M3)\nLanguage · Pincode · Reminders"]
        TMSClient["Resilient TMS Client (M2)\nRate Limit · Backoff · Idempotency"]
    end

    DB[("SQLite (WAL Mode)\nShipments, Conversations,\nMessages, Timeline, Idempotency")]
    Gemini["Gemini 2.5 Flash\n(Structured JSON Output)"]
    TMS["Mock TMS Sandbox\n(30 req/min, random 5xx,\ndropped write responses)"]

    Ops --> Routers
    Sim --> Routers
    Eval --> Routers
    Routers --> Service
    Service --> Guard
    Service --> Agent
    Service --> TMSClient
    Service --> DB
    Agent --> Gemini
    TMSClient --> DB
    TMSClient --> TMS
```
