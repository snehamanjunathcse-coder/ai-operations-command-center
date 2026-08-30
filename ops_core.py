import os
import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Iterable

import pandas as pd

DB_PATH = Path(os.getenv("OPS_DB_PATH", "ops_center.db"))


def get_conn(db_path: Path | str = DB_PATH):
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path | str = DB_PATH):
    conn = get_conn(db_path)
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            source TEXT NOT NULL,
            sender TEXT,
            subject TEXT,
            body TEXT NOT NULL,
            category TEXT,
            priority TEXT,
            ai_summary TEXT,
            recommended_action TEXT,
            owner TEXT,
            status TEXT DEFAULT 'Open',
            due_date TEXT,
            ai_engine TEXT
        );

        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            action TEXT NOT NULL,
            item_id INTEGER,
            details TEXT
        );
        """
    )
    conn.commit()
    conn.close()


def _log_with_conn(conn, action: str, item_id=None, details: str = ""):
    conn.execute(
        "INSERT INTO audit_log(created_at, action, item_id, details) VALUES(?,?,?,?)",
        (datetime.now().isoformat(timespec="seconds"), action, item_id, details),
    )


def log_action(action: str, item_id=None, details: str = "", db_path: Path | str = DB_PATH):
    conn = get_conn(db_path)
    _log_with_conn(conn, action, item_id, details)
    conn.commit()
    conn.close()


def due_date_for_priority(priority: str, now: datetime | None = None):
    now = now or datetime.now()
    days = {"High": 1, "Medium": 3, "Low": 7}.get(priority, 5)
    return (now + timedelta(days=days)).date().isoformat()


def fallback_classify(subject: str, body: str):
    text = f"{subject} {body}".lower()
    high_terms = [
        "urgent", "cannot access", "audit", "overdue", "breach", "security",
        "missing mandatory", "blocked", "outage", "legal", "deadline today"
    ]
    medium_terms = ["invoice", "onboarding", "request", "report", "renewal", "approval"]

    if any(w in text for w in high_terms):
        priority = "High"
    elif any(w in text for w in medium_terms):
        priority = "Medium"
    else:
        priority = "Low"

    if any(w in text for w in ["invoice", "purchase order", "finance", "payment"]):
        category, owner = "Finance", "Finance Operations"
    elif any(w in text for w in ["audit", "compliance", "mandatory", "documentation", "legal"]):
        category, owner = "Compliance", "Operations Lead"
    elif any(w in text for w in ["onboarding", "starter", "employee", "people"]):
        category, owner = "People Operations", "People Operations"
    elif any(w in text for w in ["customer", "access", "feature", "support", "client"]):
        category, owner = "Customer Operations", "Customer Operations"
    elif any(w in text for w in ["sales", "lead", "deal", "crm"]):
        category, owner = "Revenue Operations", "Revenue Operations"
    else:
        category, owner = "General Operations", "Operations"

    action_by_category = {
        "Finance": "Validate the financial discrepancy against the source record, assign an accountable owner, and document the resolution.",
        "Compliance": "Review the compliance gap immediately, confirm required evidence, assign remediation ownership, and record completion before the deadline.",
        "People Operations": "Confirm required onboarding inputs, create the checklist, assign owners, and verify completion before the start date.",
        "Customer Operations": "Confirm impact and customer deadline, assign the correct resolver, communicate next steps, and track through closure.",
        "Revenue Operations": "Validate lead or deal context, route to the correct owner, update the revenue workflow, and define the next action.",
        "General Operations": "Review the request, validate required information, assign an owner, and complete the next operational action.",
    }

    summary = body.strip().replace("\n", " ")
    if len(summary) > 180:
        summary = summary[:177] + "..."

    return {
        "category": category,
        "priority": priority,
        "summary": summary,
        "recommended_action": action_by_category[category],
        "owner": owner,
    }


def gemini_classify(subject: str, body: str):
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite").strip()
    if not api_key:
        return fallback_classify(subject, body), "demo-rules"

    try:
        from google import genai

        client = genai.Client(api_key=api_key)
        prompt = f"""
You are an AI Operations Analyst triaging incoming business work.

SUBJECT: {subject}
BODY: {body}

Return ONLY valid JSON with these exact keys:
category: concise business category
priority: one of High, Medium, Low
summary: maximum 35 words
recommended_action: maximum 45 words, operational and specific
owner: suggested business team or role

Prioritize compliance risk, deadlines, security, customer blockers, financial impact,
and business continuity. Do not invent facts not present in the request.
"""
        response = client.models.generate_content(model=model, contents=prompt)
        raw = (response.text or "").strip().replace("```json", "").replace("```", "").strip()
        data = json.loads(raw)
        required = {"category", "priority", "summary", "recommended_action", "owner"}
        if not required.issubset(data):
            raise ValueError("Incomplete model response")
        if data["priority"] not in {"High", "Medium", "Low"}:
            data["priority"] = "Medium"
        return data, f"gemini:{model}"
    except Exception:
        return fallback_classify(subject, body), "fallback-rules"


def create_item(source: str, sender: str, subject: str, body: str, db_path: Path | str = DB_PATH):
    conn = get_conn(db_path)
    cur = conn.execute(
        "INSERT INTO items(created_at,source,sender,subject,body,status) VALUES(?,?,?,?,?,?)",
        (datetime.now().isoformat(timespec="seconds"), source, sender, subject, body, "Unprocessed"),
    )
    item_id = cur.lastrowid
    _log_with_conn(conn, "ITEM_CREATED", item_id, subject)
    conn.commit()
    conn.close()
    return item_id


def process_item(item_id: int, db_path: Path | str = DB_PATH):
    conn = get_conn(db_path)
    row = conn.execute("SELECT * FROM items WHERE id=?", (item_id,)).fetchone()
    conn.close()
    if not row:
        return None

    result, engine = gemini_classify(row["subject"] or "", row["body"])
    due = due_date_for_priority(result["priority"])

    conn = get_conn(db_path)
    conn.execute(
        """
        UPDATE items SET category=?, priority=?, ai_summary=?, recommended_action=?,
        owner=?, status='Open', due_date=?, ai_engine=? WHERE id=?
        """,
        (
            result["category"], result["priority"], result["summary"],
            result["recommended_action"], result["owner"], due, engine, item_id,
        ),
    )
    _log_with_conn(
        conn, "AI_CLASSIFIED", item_id,
        f"engine={engine}; priority={result['priority']}; category={result['category']}"
    )
    conn.commit()
    conn.close()
    return result


def update_status(item_id: int, new_status: str, db_path: Path | str = DB_PATH):
    conn = get_conn(db_path)
    conn.execute("UPDATE items SET status=? WHERE id=?", (new_status, item_id))
    _log_with_conn(conn, "STATUS_UPDATED", item_id, new_status)
    conn.commit()
    conn.close()


def load_items(db_path: Path | str = DB_PATH):
    conn = get_conn(db_path)
    df = pd.read_sql_query("SELECT * FROM items ORDER BY id DESC", conn)
    conn.close()
    return df


def load_audit(db_path: Path | str = DB_PATH):
    conn = get_conn(db_path)
    df = pd.read_sql_query("SELECT * FROM audit_log ORDER BY id DESC", conn)
    conn.close()
    return df


def clear_all(db_path: Path | str = DB_PATH):
    conn = get_conn(db_path)
    conn.execute("DELETE FROM audit_log")
    conn.execute("DELETE FROM items")
    conn.commit()
    conn.close()


def seed_demo(db_path: Path | str = DB_PATH, force: bool = False):
    init_db(db_path)
    conn = get_conn(db_path)
    count = conn.execute("SELECT COUNT(*) c FROM items").fetchone()["c"]
    if count and not force:
        conn.close()
        return
    if force:
        conn.execute("DELETE FROM audit_log")
        conn.execute("DELETE FROM items")

    now = datetime.now()
    demo = [
        # source, sender, subject, body, category, priority, owner, status, days_to_due
        ("Email", "Enterprise Client", "Urgent account access blocker", "Customer cannot access the account and has an executive client meeting in two hours.", "Customer Operations", "High", "Customer Operations", "Open", 0),
        ("Compliance", "QA Team", "Audit documentation gap", "Three records are missing mandatory review notes before Friday's internal audit.", "Compliance", "High", "Operations Lead", "In Progress", -1),
        ("Finance", "Vendor", "Invoice mismatch", "Invoice INV-2034 is 18% higher than the approved purchase order and needs validation.", "Finance", "Medium", "Finance Operations", "Open", 2),
        ("People Operations", "HR", "New starter onboarding", "Create the access checklist and onboarding tasks for an employee starting next Monday.", "People Operations", "Medium", "People Operations", "Waiting", 3),
        ("Support", "Customer B", "Automated export request", "Customer wants monthly exports automatically emailed to their finance team.", "Customer Operations", "Low", "Customer Operations", "Done", 5),
        ("Operations", "Team Lead", "Weekly report source files", "Two source files arrived late for the weekly operations report; final report has now been completed.", "General Operations", "Medium", "Operations", "Done", -2),
        ("Sales", "Account Executive", "Enterprise lead handoff", "A qualified enterprise prospect requested pricing and security documentation before procurement review.", "Revenue Operations", "High", "Revenue Operations", "Open", 1),
        ("Operations", "Regional Manager", "Policy update distribution", "Publish the updated operating policy and confirm team acknowledgement this week.", "General Operations", "Low", "Operations", "Open", 6),
    ]

    for source, sender, subject, body, category, priority, owner, status, days in demo:
        created = now - timedelta(days=3 if status == "Done" else 1)
        due = (now + timedelta(days=days)).date().isoformat()
        cur = conn.execute(
            """
            INSERT INTO items(created_at,source,sender,subject,body,category,priority,ai_summary,
                              recommended_action,owner,status,due_date,ai_engine)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                created.isoformat(timespec="seconds"), source, sender, subject, body,
                category, priority, body, fallback_classify(subject, body)["recommended_action"],
                owner, status, due, "demo-seed",
            ),
        )
        _log_with_conn(conn, "DEMO_ITEM_CREATED", cur.lastrowid, subject)
    conn.commit()
    conn.close()


def bulk_create(records: Iterable[dict], db_path: Path | str = DB_PATH):
    created_ids = []
    for record in records:
        body = str(record.get("body", "")).strip()
        if not body:
            continue
        item_id = create_item(
            str(record.get("source", "Other")),
            str(record.get("sender", "Imported")),
            str(record.get("subject", "Imported request")),
            body,
            db_path=db_path,
        )
        process_item(item_id, db_path=db_path)
        created_ids.append(item_id)
    return created_ids


def enrich_metrics(df: pd.DataFrame):
    if df.empty:
        return df.copy()
    out = df.copy()
    today = pd.Timestamp(datetime.now().date())
    out["due_dt"] = pd.to_datetime(out["due_date"], errors="coerce")
    out["is_overdue"] = (out["due_dt"] < today) & (~out["status"].isin(["Done"]))
    out["sla_state"] = "On track"
    out.loc[out["is_overdue"], "sla_state"] = "Overdue"
    out.loc[out["status"] == "Done", "sla_state"] = "Completed"
    return out


def management_brief(df: pd.DataFrame):
    if df.empty:
        return "No operational activity yet."
    d = enrich_metrics(df)
    total = len(d)
    high = int((d["priority"] == "High").sum())
    overdue = int(d["is_overdue"].sum())
    open_work = int((~d["status"].isin(["Done"])).sum())
    done = int((d["status"] == "Done").sum())
    completion = round(done / total * 100) if total else 0
    cats = d["category"].dropna().value_counts().head(3)
    topcats = ", ".join(f"{k} ({v})" for k, v in cats.items()) or "N/A"
    overdue_subjects = d.loc[d["is_overdue"], "subject"].head(3).tolist()
    risk_text = "; ".join(overdue_subjects) if overdue_subjects else "No overdue items"
    return (
        f"EXECUTIVE OPERATIONS BRIEF\n\n"
        f"Volume: {total} tracked items | Open work: {open_work} | Completed: {done} ({completion}%)\n"
        f"Risk: {high} high-priority items | {overdue} overdue items\n"
        f"Primary work areas: {topcats}\n"
        f"Immediate attention: {risk_text}.\n\n"
        "Recommended management action: clear overdue high-impact work first, confirm accountable owners, "
        "then review repeated categories for automation or process redesign opportunities."
    )
