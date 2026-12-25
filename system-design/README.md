# System Design Diagrams

Quick visual reference for the **Dellivery NDR Rescue** architecture, runtime flows, resilience strategy, state machine, and database schema (ideal for the 20-minute walkthrough).

| Diagram | Focus |
| --- | --- |
| [01-high-level-architecture.md](./01-high-level-architecture.md) | Component layout: React UI, FastAPI backend, Guardrails, Gemini, SQLite, TMS Sandbox |
| [02-conversation-sequence.md](./02-conversation-sequence.md) | End-to-end turn flow: STOP check → PII mask → LLM → Confirm → Idempotent TMS write-back |
| [03-tms-resilience-flow.md](./03-tms-resilience-flow.md) | Sliding-window rate limiter, exponential backoff + jitter, SHA-256 idempotency ledger |
| [04-agent-state-machine.md](./04-agent-state-machine.md) | Conversation & shipment states (incl. single reminder, STOP opt-out, Human Takeover) |
| [05-er-diagram.md](./05-er-diagram.md) | Database schema matching `backend/app/db/schema.sql` |
