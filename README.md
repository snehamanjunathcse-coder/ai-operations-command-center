# AI Operations Command Center

[![Live App](https://img.shields.io/badge/Live%20App-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://ai-operations-command-center-gmgcqnpeadoeqpshe8cnyy.streamlit.app/)
![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
![Gemini](https://img.shields.io/badge/AI-Gemini-4285F4)

An AI-assisted operations workspace that converts unstructured business requests into prioritized, routed and trackable work.

## Problem

Operational requests often arrive through multiple channels with inconsistent urgency, unclear ownership and limited visibility. Manual triage can lead to missed deadlines and inconsistent decisions.

## Workflow

`Request → classification → priority → owner → due date → human review → work queue → dashboard → audit trail`

## Key capabilities

- AI-assisted categorization, prioritization and routing
- SLA-style due dates and overdue-risk tracking
- Human-in-the-loop status review
- Single-request and CSV bulk intake
- KPI dashboard and management brief
- Search, filters and operational exports
- Complete activity/audit history
- Deterministic rules fallback when the LLM is unavailable

## Stack

Python · Streamlit · Gemini API · SQLite · pandas

## Design decisions

**Human oversight.** AI proposes decisions; people retain control over operational status changes.

**Graceful degradation.** A deterministic rules engine keeps core workflows available when the external AI service is unavailable.

**Traceability.** Intake, automated decisions and human changes are recorded in an audit trail.

## Run locally

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

Optional Gemini configuration:

```text
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-2.5-flash-lite
```

Never commit API keys to source control.

## Production roadmap

A production version could add n8n-based channel ingestion, PostgreSQL/Supabase, authentication/RBAC, notification workflows, retry/dead-letter handling and model-quality monitoring.
