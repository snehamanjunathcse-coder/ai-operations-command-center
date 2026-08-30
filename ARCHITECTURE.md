# Architecture

```mermaid
flowchart LR
    A[Email / Form / CSV / Future Webhook] --> B[Intake Layer]
    B --> C[LLM Classification]
    C --> D[Deterministic Fallback]
    C --> E[Structured Operational Record]
    D --> E
    E --> F[Priority + SLA Engine]
    F --> G[(SQLite / Future PostgreSQL)]
    G --> H[Human Review Queue]
    H --> I[KPI Dashboard]
    H --> J[Management Brief]
    H --> K[Audit Trail]
    G --> L[CSV Export / Future API]
```

## Governance model
The LLM proposes classification, urgency, owner, summary, and next action. The user retains control over operational state changes. This demonstrates a human-in-the-loop pattern suitable for business workflows where traceability matters.

## Reliability pattern
If Gemini is unavailable or no API key is configured, deterministic business rules provide a fallback. The demo therefore remains functional without external services.
