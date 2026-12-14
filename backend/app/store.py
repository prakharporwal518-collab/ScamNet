"""SQLite storage for detections from the phone and Golden Hour Rescue cases.

Privacy: message text is redacted before saving (OTP-like numbers, card and account
numbers are masked) and cut to 160 characters.
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(os.environ.get("SCAMNET_DB", Path(__file__).resolve().parent.parent / "scamnet.db"))


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with connect() as c:
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                source TEXT NOT NULL,
                sender TEXT,
                snippet TEXT NOT NULL,
                risk_score INTEGER NOT NULL,
                risk_level TEXT NOT NULL,
                categories TEXT NOT NULL,
                reasons TEXT NOT NULL,
                is_demo INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS cases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                fraud_type TEXT NOT NULL,
                amount REAL,
                transaction_id TEXT,
                receiver TEXT,
                checklist TEXT NOT NULL,
                ack_number TEXT,
                is_demo INTEGER NOT NULL DEFAULT 0
            );
            """
        )


_OTP_RE = re.compile(r"\b\d{4,8}\b")
_LONG_NUM_RE = re.compile(r"\b\d{9,18}\b")


def redact(text: str) -> str:
    text = _LONG_NUM_RE.sub(lambda m: "X" * (len(m.group()) - 4) + m.group()[-4:], text)
    text = _OTP_RE.sub("****", text)
    return text[:160]


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def add_event(source: str, sender: str | None, text: str, det: dict, is_demo: bool = False) -> int:
    with connect() as c:
        cur = c.execute(
            "INSERT INTO events (created_at, source, sender, snippet, risk_score, risk_level, categories, reasons, is_demo)"
            " VALUES (?,?,?,?,?,?,?,?,?)",
            (now(), source, sender, redact(text), det["risk_score"], det["risk_level"],
             json.dumps(det["categories"]), json.dumps(det["reasons"]), int(is_demo)),
        )
        return cur.lastrowid


def list_events(limit: int = 50) -> list[dict]:
    with connect() as c:
        rows = c.execute("SELECT * FROM events ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["categories"] = json.loads(d["categories"])
        d["reasons"] = json.loads(d["reasons"])
        d["is_demo"] = bool(d["is_demo"])
        out.append(d)
    return out


def add_case(fraud_type: str, amount, transaction_id, receiver, checklist: list, is_demo: bool = False,
             created_at: str | None = None) -> int:
    with connect() as c:
        cur = c.execute(
            "INSERT INTO cases (created_at, fraud_type, amount, transaction_id, receiver, checklist, is_demo)"
            " VALUES (?,?,?,?,?,?,?)",
            (created_at or now(), fraud_type, amount, transaction_id, receiver, json.dumps(checklist), int(is_demo)),
        )
        return cur.lastrowid


def update_case(case_id: int, checklist: list | None = None, ack_number: str | None = None) -> dict | None:
    with connect() as c:
        if checklist is not None:
            c.execute("UPDATE cases SET checklist=? WHERE id=?", (json.dumps(checklist), case_id))
        if ack_number is not None:
            c.execute("UPDATE cases SET ack_number=? WHERE id=?", (ack_number, case_id))
        row = c.execute("SELECT * FROM cases WHERE id=?", (case_id,)).fetchone()
    return _case(row) if row else None


def _case(r) -> dict:
    d = dict(r)
    d["checklist"] = json.loads(d["checklist"])
    d["is_demo"] = bool(d["is_demo"])
    return d


def list_cases(limit: int = 200) -> list[dict]:
    with connect() as c:
        rows = c.execute("SELECT * FROM cases ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [_case(r) for r in rows]


def clear_demo() -> None:
    with connect() as c:
        c.execute("DELETE FROM events WHERE is_demo=1")
        c.execute("DELETE FROM cases WHERE is_demo=1")
