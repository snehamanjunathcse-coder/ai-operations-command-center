# Interview Guide — AI Operations Command Center

## “Tell me about the project.”
I built a self-directed AI Operations Command Center to solve a common operational problem: unstructured requests arrive through multiple channels and teams manually classify urgency, assign ownership, track deadlines, and prepare reporting. The application converts each request into structured operational work, applies priority-based SLA dates, keeps a human approval layer, and produces dashboards and audit history.

## “Why did you use AI?”
The AI is used where human teams normally spend repetitive judgment time: interpreting unstructured text, categorizing it, summarizing it, and proposing a next action. Deterministic rules handle the fallback path, while humans remain responsible for status decisions.

## “Why not automate everything?”
For operational or compliance-sensitive workflows, full autonomy can create governance risk. I designed the system as decision support: AI recommends, the system tracks, and a human approves meaningful workflow state changes.

## “How would you make this production-ready?”
I would separate services, move SQLite to PostgreSQL, add authentication/RBAC, use n8n or another orchestration layer for external channels, add retries/dead-letter queues, build evaluation datasets for classification quality, add observability, and implement secret management and environment-specific deployment.

## “What did you personally build?”
The workflow design, Python application, data model, classification logic, Gemini integration path, SLA logic, human-review flow, dashboard, audit logging, CSV ingestion/export, documentation, and demo scenario are part of this portfolio implementation.

## Important honesty line
Do not claim this was deployed inside a real company or produced real employer savings. Describe the **business outcome it is designed to create** and the **capabilities the working demo proves**.
