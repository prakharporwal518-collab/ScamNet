"""ScamNet API.

Run (from the backend/ folder):
    uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
Docs:    http://127.0.0.1:8000/docs
Web app: http://127.0.0.1:8000/          (after building dashboard/, see README)
"""
from __future__ import annotations

import csv
from contextlib import asynccontextmanager
from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import graph, store
from .detector import analyze_message, analyze_url, level_for
from .rescue import build_complaint, extract_transaction

ROOT = Path(__file__).resolve().parents[2]
WEB_DIST = ROOT / "dashboard" / "dist"
SAMPLES = ROOT / "data" / "sample_messages.csv"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    store.init_db()
    yield


app = FastAPI(title="ScamNet API", version="0.2.0", lifespan=lifespan,
              description="AI-powered scam detection and Golden Hour Rescue for victims of financial fraud.")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


# ---------- models ----------
class MessageIn(BaseModel):
    text: str = Field(..., min_length=1, examples=["Dear customer your SBI KYC is pending. Update within 24 hours or account will be blocked: http://sbi-kyc-update.xyz"])
    source: str = Field("web", examples=["web", "sms", "whatsapp"])


class PhoneEventIn(BaseModel):
    text: str = Field(..., min_length=1)
    sender: str | None = Field(None, examples=["VM-SBIINB", "+91XXXXXXXXXX"])
    source: str = Field("sms", examples=["sms", "notification"])
    device: str | None = None


class UrlIn(BaseModel):
    url: str = Field(..., examples=["http://hdfc-reward-claim.online/login"])


class ExtractIn(BaseModel):
    text: str = Field(..., examples=["Rs.4,999.00 debited from A/c XX1234 to winner.prize@ybl on 12-12-2026 18:42. UTR 634512987654"])


class RescueIn(BaseModel):
    name: str | None = None
    fraud_type: str = Field("upi", examples=["upi", "card", "investment", "impersonation", "identity"])
    language: str = Field("en", examples=["en", "hi"])
    description: str | None = None
    evidence_text: str | None = Field(None, description="Payment SMS or text copied from the screenshot")
    amount: float | None = None
    transaction_id: str | None = None
    receiver: str | None = None
    save_case: bool = True


class CaseUpdate(BaseModel):
    checklist: list[dict] | None = None
    ack_number: str | None = None


# ---------- detection ----------
@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/analyze/message")
def analyze(msg: MessageIn):
    return {"source": msg.source, **asdict(analyze_message(msg.text))}


@app.post("/api/analyze/url")
def analyze_link(body: UrlIn):
    points, reasons = analyze_url(body.url)
    score = min(100, points)
    return {"url": body.url, "risk_score": score, "risk_level": level_for(score), "reasons": reasons}


# ---------- real messages from the phone ----------
@app.post("/api/events")
def phone_event(ev: PhoneEventIn):
    """Called by the Android app for every incoming SMS. Returns the verdict and stores a redacted record."""
    det = asdict(analyze_message(ev.text))
    event_id = store.add_event(ev.source, ev.sender, ev.text, det)
    return {"event_id": event_id, **det}


@app.get("/api/events")
def get_events(limit: int = 50):
    return store.list_events(limit)


# ---------- Golden Hour Rescue ----------
@app.post("/api/rescue/extract")
def extract(body: ExtractIn):
    return extract_transaction(body.text)


@app.post("/api/rescue/complaint")
def complaint(body: RescueIn):
    details = extract_transaction(body.evidence_text) if body.evidence_text else {}
    for key in ("amount", "transaction_id", "receiver"):
        if getattr(body, key) not in (None, ""):
            details[key] = getattr(body, key)
    details["name"] = body.name
    details["description"] = body.description
    result = build_complaint(details, body.fraud_type, body.language)
    case_id = None
    if body.save_case:
        case_id = store.add_case(result["fraud_type"], details.get("amount"), details.get("transaction_id"),
                                 details.get("receiver"), result["checklist"])
    return {"case_id": case_id, "extracted": {k: details.get(k) for k in ("amount", "transaction_id", "receiver", "date", "time")}, **result}


@app.get("/api/cases")
def cases():
    return store.list_cases()


@app.patch("/api/cases/{case_id}")
def patch_case(case_id: int, body: CaseUpdate):
    case = store.update_case(case_id, body.checklist, body.ack_number)
    if not case:
        raise HTTPException(404, "Case not found")
    return case


# ---------- fraud-ring graph ----------
@app.get("/api/graph")
def fraud_graph():
    return graph.build_graph()


# ---------- demo data ----------
@app.post("/api/demo/seed")
def demo_seed():
    store.clear_demo()
    n_cases = graph.seed_demo()
    n_events = 0
    if SAMPLES.exists():
        for row in csv.DictReader(SAMPLES.open(encoding="utf-8")):
            det = asdict(analyze_message(row["text"]))
            store.add_event("sms (demo)", "DEMO", row["text"], det, is_demo=True)
            n_events += 1
    return {"demo_cases": n_cases, "demo_events": n_events}


@app.post("/api/demo/clear")
def demo_clear():
    store.clear_demo()
    return {"cleared": True}


# ---------- web app ----------
if WEB_DIST.exists():
    app.mount("/assets", StaticFiles(directory=WEB_DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def web(path: str):
        target = WEB_DIST / path
        if path and target.is_file():
            return FileResponse(target)
        return FileResponse(WEB_DIST / "index.html")
else:
    @app.get("/", include_in_schema=False)
    def root():
        return JSONResponse({"message": "ScamNet API is running. Build the web app (dashboard/) to see it here.",
                             "docs": "/docs"})
