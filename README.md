# AI Operations Command Center

**Portfolio project for AI Operations / AI Automation / AI Implementation roles.**

A zero-cost, recruiter-demo-ready system that turns unstructured operational requests into prioritized, routed, trackable work with SLA visibility, human review, auditability, and management reporting.

## Why this exists
Operations teams receive work through email, support, finance, HR, compliance, and sales channels. Manual triage creates inconsistent priorities, lost deadlines, slow routing, and weak management visibility.

This project demonstrates how an AI-enabled operations layer can standardize that workflow without removing human accountability.

## End-to-end workflow

`Request → AI classification → priority → owner → SLA due date → human review → work queue → KPI dashboard → management brief → audit trail`

## Features
- Single-request AI intake
- Bulk CSV intake
- LLM classification with structured JSON output
- Deterministic fallback engine when no API key is present
- High / Medium / Low prioritization
- Suggested business owner and recommended action
- SLA-style due dates and overdue detection
- Human-in-the-loop status approval
- Search and operational filters
- KPI dashboard and risk queue
- Executive operations brief
- CSV exports
- Audit trail for system and human actions
- Recruiter demo reset

## Stack
- Python
- Streamlit
- SQLite
- pandas
- Google Gemini Developer API (optional)
- GitHub
- Streamlit Community Cloud

## Zero-cost architecture
The app works **without any API key** using Demo AI Mode. For real LLM classification, set a Gemini API key. The default model is `gemini-2.5-flash-lite`, selected for lightweight portfolio use and current free-tier availability.

## Run locally

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

## Optional Gemini setup

```bash
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-2.5-flash-lite
```

Never commit API keys to GitHub.

## Recruiter demo flow
1. Open **Executive Dashboard** and explain the operational problem.
2. Show an overdue compliance item and a high-priority customer blocker.
3. Open **AI Intake** and paste a new messy business request.
4. Show the generated category, priority, action, owner, and due date.
5. Open **Operations Queue**, filter High priority, and update an item after human review.
6. Show **Management Brief** and **Audit Trail**.

A complete demo takes about 90 seconds.

## Business value demonstrated
- Faster and more consistent operational triage
- Clear accountability and ownership
- Risk/SLA visibility
- Human governance over AI decisions
- Reduced manual reporting effort
- Traceable operational decisions
- Identification of repeatable automation opportunities

## Production extensions
- n8n orchestration for Gmail / Slack / Teams / CRM inputs
- PostgreSQL / Supabase
- authentication and role-based access
- retry queues and dead-letter handling
- automated notifications
- model evaluation dataset and accuracy monitoring
- scheduled management summaries

## Portfolio positioning
This is not presented as a production system deployed at a real employer. It is a **self-directed portfolio implementation** designed to demonstrate AI operations, workflow automation, technical product thinking, and practical business-process design.
