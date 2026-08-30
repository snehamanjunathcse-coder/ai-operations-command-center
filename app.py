import os
from datetime import datetime

import pandas as pd
import streamlit as st

from ops_core import (
    DB_PATH,
    bulk_create,
    clear_all,
    create_item,
    enrich_metrics,
    init_db,
    load_audit,
    load_items,
    management_brief,
    process_item,
    seed_demo,
    update_status,
)

st.set_page_config(page_title="AI Operations Command Center", page_icon="⚙️", layout="wide")
init_db()
seed_demo()

st.title("⚙️ AI Operations Command Center")
st.caption("AI-assisted intake · intelligent prioritization · SLA tracking · human review · auditability · executive reporting")

with st.sidebar:
    st.subheader("System status")
    ai_engine = "Gemini API" if os.getenv("GEMINI_API_KEY") else "Demo AI Mode"
    st.write(f"**AI engine:** {ai_engine}")
    st.write("**Data store:** SQLite")
    st.write("**Human approval:** Enabled")
    st.write("**Demo cost:** ₹0")

    st.divider()
    if st.button("⚡ Process unprocessed items", use_container_width=True):
        current = load_items()
        ids = current.loc[current["status"] == "Unprocessed", "id"].tolist()
        for item_id in ids:
            process_item(int(item_id))
        st.success(f"Processed {len(ids)} item(s).")
        st.rerun()

    if st.button("↻ Reset recruiter demo", use_container_width=True):
        seed_demo(force=True)
        st.success("Demo restored.")
        st.rerun()


tabs = st.tabs([
    "📊 Executive Dashboard",
    "📥 AI Intake",
    "✅ Operations Queue",
    "🧠 Management Brief",
    "🧾 Audit Trail",
])

with tabs[0]:
    df = enrich_metrics(load_items())
    total = len(df)
    high = int((df["priority"] == "High").sum()) if total else 0
    overdue = int(df["is_overdue"].sum()) if total else 0
    open_work = int((~df["status"].isin(["Done"])).sum()) if total else 0
    completion = round((df["status"] == "Done").mean() * 100) if total else 0

    a, b, c, d, e = st.columns(5)
    a.metric("Tracked work", total)
    b.metric("High priority", high)
    c.metric("Overdue", overdue)
    d.metric("Open work", open_work)
    e.metric("Completion", f"{completion}%")

    st.divider()
    c1, c2, c3 = st.columns(3)
    with c1:
        st.subheader("Priority mix")
        if total:
            st.bar_chart(df["priority"].fillna("Unprocessed").value_counts())
    with c2:
        st.subheader("Work by category")
        if total:
            st.bar_chart(df["category"].fillna("Unprocessed").value_counts().head(8))
    with c3:
        st.subheader("Status")
        if total:
            st.bar_chart(df["status"].value_counts())

    st.subheader("⚠️ Attention required")
    attention = df[(df["is_overdue"]) | (df["priority"] == "High")].copy()
    if attention.empty:
        st.success("No high-risk work currently requires escalation.")
    else:
        st.dataframe(
            attention[["id", "subject", "category", "priority", "owner", "status", "due_date", "sla_state"]],
            use_container_width=True,
            hide_index=True,
        )

with tabs[1]:
    left, right = st.columns([1.15, 0.85])

    with left:
        st.subheader("Create operational request")
        with st.form("single_intake"):
            c1, c2 = st.columns(2)
            source = c1.selectbox("Source", ["Email", "Support", "Operations", "Finance", "HR", "Compliance", "Sales", "Other"])
            sender = c2.text_input("Sender / team", "Operations Team")
            subject = st.text_input("Subject")
            body = st.text_area("Request / message", height=150, placeholder="Paste an unstructured business request here...")
            submitted = st.form_submit_button("✨ Create & AI-process", use_container_width=True)

        if submitted and body.strip():
            item_id = create_item(source, sender, subject or "Operational request", body)
            result = process_item(item_id)
            st.success(f"Item #{item_id} was classified, prioritized, routed, and logged.")
            if result:
                st.json(result)

    with right:
        st.subheader("Bulk intake from CSV")
        st.write("Upload multiple requests. Required column: **body**. Optional: source, sender, subject.")
        uploaded = st.file_uploader("CSV file", type=["csv"], label_visibility="collapsed")
        if uploaded is not None:
            try:
                incoming = pd.read_csv(uploaded)
                st.dataframe(incoming.head(8), use_container_width=True, hide_index=True)
                if "body" not in incoming.columns:
                    st.error("CSV must contain a 'body' column.")
                elif st.button("Process CSV with AI", use_container_width=True):
                    created = bulk_create(incoming.to_dict("records"))
                    st.success(f"Processed {len(created)} requests.")
                    st.rerun()
            except Exception as exc:
                st.error(f"Could not read CSV: {exc}")

        st.download_button(
            "Download sample CSV",
            data="source,sender,subject,body\nCompliance,QA Team,Audit gap,Two mandatory records are missing before Friday's audit.\nFinance,Vendor,Invoice mismatch,Invoice exceeds the approved PO and needs review.\n",
            file_name="operations_intake_template.csv",
            mime="text/csv",
            use_container_width=True,
        )

    st.divider()
    st.subheader("Recent AI decisions")
    recent = enrich_metrics(load_items()).head(10)
    st.dataframe(
        recent[["id", "source", "subject", "category", "priority", "owner", "status", "due_date", "ai_engine"]],
        use_container_width=True,
        hide_index=True,
    )

with tabs[2]:
    df = enrich_metrics(load_items())
    usable = df[df["status"] != "Unprocessed"].copy()

    st.subheader("Filter work queue")
    f1, f2, f3, f4 = st.columns(4)
    priorities = f1.multiselect("Priority", ["High", "Medium", "Low"], default=["High", "Medium", "Low"])
    statuses_available = ["Open", "In Progress", "Waiting", "Done"]
    statuses = f2.multiselect("Status", statuses_available, default=statuses_available)
    categories = sorted([x for x in usable["category"].dropna().unique().tolist()])
    selected_categories = f3.multiselect("Category", categories, default=categories)
    search = f4.text_input("Search", placeholder="subject, owner...")

    if not usable.empty:
        filtered = usable[
            usable["priority"].isin(priorities)
            & usable["status"].isin(statuses)
            & usable["category"].isin(selected_categories)
        ].copy()
        if search:
            needle = search.lower()
            filtered = filtered[
                filtered["subject"].fillna("").str.lower().str.contains(needle)
                | filtered["owner"].fillna("").str.lower().str.contains(needle)
                | filtered["category"].fillna("").str.lower().str.contains(needle)
            ]

        priority_order = pd.Categorical(filtered["priority"], ["High", "Medium", "Low"], ordered=True)
        filtered = filtered.assign(_priority_order=priority_order).sort_values(["is_overdue", "_priority_order", "due_dt"], ascending=[False, True, True])

        export_cols = ["id", "source", "sender", "subject", "category", "priority", "owner", "status", "due_date", "sla_state", "ai_summary", "recommended_action"]
        st.download_button(
            "⬇️ Export filtered queue",
            filtered[export_cols].to_csv(index=False),
            file_name=f"operations_queue_{datetime.now().date().isoformat()}.csv",
            mime="text/csv",
        )

        for _, row in filtered.iterrows():
            risk = "🚨" if row["is_overdue"] else "🔴" if row["priority"] == "High" else "🟠" if row["priority"] == "Medium" else "🟢"
            with st.expander(f"{risk} #{row['id']} · {row['priority']} · {row['subject']} — {row['status']}"):
                a, b, c = st.columns(3)
                a.write(f"**Category:** {row['category']}")
                b.write(f"**Owner:** {row['owner']}")
                c.write(f"**SLA:** {row['sla_state']} · Due {row['due_date']}")
                st.write(f"**AI summary:** {row['ai_summary']}")
                st.write(f"**Recommended action:** {row['recommended_action']}")
                st.caption(f"Decision engine: {row['ai_engine']}")

                new_status = st.selectbox(
                    "Human-reviewed status",
                    statuses_available,
                    index=statuses_available.index(row["status"]) if row["status"] in statuses_available else 0,
                    key=f"status_{row['id']}",
                )
                if st.button("Save review", key=f"save_{row['id']}"):
                    update_status(int(row["id"]), new_status)
                    st.success("Status updated and audit logged.")
                    st.rerun()
    else:
        st.info("No processed items yet.")

with tabs[3]:
    df = load_items()
    brief = management_brief(df)
    st.subheader("Executive operations brief")
    st.code(brief, language=None)
    st.download_button(
        "Download management brief",
        brief,
        file_name=f"executive_operations_brief_{datetime.now().date().isoformat()}.txt",
        mime="text/plain",
    )

    st.divider()
    st.subheader("What this demonstrates")
    st.write(
        "The command center converts unstructured requests into structured operational decisions, "
        "keeps a human in the approval loop, tracks SLA risk, and turns workflow data into management visibility."
    )

with tabs[4]:
    audit = load_audit().head(250)
    st.subheader("Immutable-style activity history")
    st.caption("Every intake, AI decision, and human status change is recorded for traceability.")
    st.dataframe(audit, use_container_width=True, hide_index=True)
    st.download_button(
        "Export audit log",
        audit.to_csv(index=False),
        file_name="audit_log.csv",
        mime="text/csv",
    )
