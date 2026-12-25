# 04 — Agent & Shipment State Machine

```mermaid
stateDiagram-v2
    [*] --> pending: NDR ingested
    pending --> contacted: AI sends reason-aware opener
    contacted --> awaiting_confirmation: Structured outcome extracted\n(valid pincode)
    awaiting_confirmation --> rescued: Customer confirms\n(reattempt / address / prepaid)
    awaiting_confirmation --> rto_confirmed: Customer confirms return (RTO)
    awaiting_confirmation --> contacted: Customer declines confirmation\n& asks for change
    contacted --> contacted: Single reminder sent\n(hard cap: 1)
    contacted --> opted_out: Hard "STOP" keyword\n(no LLM call)
    awaiting_confirmation --> opted_out: Hard "STOP" keyword
    contacted --> human_takeover: Ops enables Takeover
    awaiting_confirmation --> human_takeover: Ops enables Takeover
    human_takeover --> contacted: Ops disables Takeover
    contacted --> closed: Abusive / off-topic close
    rescued --> [*]
    rto_confirmed --> [*]
    opted_out --> [*]
    closed --> [*]
```
