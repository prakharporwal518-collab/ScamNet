import os
import tempfile

os.environ["SCAMNET_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

SCAM = ("Dear customer your SBI KYC is pending. Update within 24 hours or your account "
        "will be blocked: http://sbi-kyc-update.xyz")


def client():
    return TestClient(app)


def test_health():
    with client() as c:
        assert c.get("/api/health").json() == {"status": "ok"}


def test_scam_message_is_high_risk():
    with client() as c:
        r = c.post("/api/analyze/message", json={"text": SCAM}).json()
        assert r["risk_level"] == "HIGH" and r["reasons"]


def test_normal_message_is_low_risk():
    with client() as c:
        r = c.post("/api/analyze/message", json={"text": "Hey, are we meeting for lunch at 2?"}).json()
        assert r["risk_level"] == "LOW"


def test_suspicious_url():
    with client() as c:
        r = c.post("/api/analyze/url", json={"url": "http://hdfc-reward-claim.online/login"}).json()
        assert r["risk_score"] >= 40


def test_phone_event_is_stored_redacted():
    with client() as c:
        r = c.post("/api/events", json={"text": "Your OTP is 482913. " + SCAM, "sender": "VM-FAKE"}).json()
        assert r["risk_level"] == "HIGH"
        latest = c.get("/api/events").json()[0]
        assert "482913" not in latest["snippet"]
        assert latest["sender"] == "VM-FAKE"


def test_extract_transaction():
    with client() as c:
        text = "Rs.4,999.00 debited from A/c XX1234 to winner.prize@ybl on 12-12-2026 18:42. UTR 634512987654"
        r = c.post("/api/rescue/extract", json={"text": text}).json()
        assert r["amount"] == 4999.0
        assert r["transaction_id"] == "634512987654"
        assert r["receiver"] == "winner.prize@ybl"


def test_complaint_creates_case_and_checklist_updates():
    with client() as c:
        r = c.post("/api/rescue/complaint", json={
            "name": "Test User", "language": "hi",
            "evidence_text": "Rs.2,000 debited to fake@okaxis UTR 123456789012"}).json()
        assert "123456789012" in r["complaint_text"]
        assert r["next_steps"][0].startswith("Call 1930")
        cl = r["checklist"]
        cl[0]["done"] = True
        upd = c.patch(f"/api/cases/{r['case_id']}", json={"checklist": cl, "ack_number": "ACK123"}).json()
        assert upd["checklist"][0]["done"] and upd["ack_number"] == "ACK123"


def test_demo_graph_flags_mules():
    with client() as c:
        c.post("/api/demo/seed")
        g = c.get("/api/graph").json()
        mules = {n["id"] for n in g["nodes"] if n["kind"] == "mule"}
        assert "quickrefund@ybl" in mules
        assert "single.seller@okhdfc" not in mules
        c.post("/api/demo/clear")
        assert all(not e["is_demo"] for e in c.get("/api/events").json())
