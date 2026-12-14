"""Golden Hour Rescue: turn a victim's details into next steps and a complaint draft.

ScamNet drafts and guides. The victim submits the complaint themselves on
cybercrime.gov.in / via 1930 and with their bank. Nothing here claims money recovery.
"""
from __future__ import annotations

import re
from datetime import datetime

TXN_ID_RE = re.compile(r"\b(?:utr|ref(?:erence)?|txn|transaction)\s*(?:no\.?|id|number)?\s*[:#-]?\s*([A-Z0-9]{8,22})\b", re.I)
UTR_RE = re.compile(r"\b(\d{12})\b")
AMOUNT_RE = re.compile(r"(?:rs\.?|inr|₹)\s?([\d,]+(?:\.\d{1,2})?)", re.I)
UPI_RE = re.compile(r"\b([\w.\-]{2,}@[a-z]{2,})\b", re.I)
TIME_RE = re.compile(r"\b(\d{1,2}[:.]\d{2}\s?(?:am|pm)?)\b", re.I)
DATE_RE = re.compile(r"\b(\d{1,2}[-/ ](?:\d{1,2}|[a-z]{3})[-/ ]\d{2,4})\b", re.I)

# Fraud type -> where to report. Kept as data so it is easy to review and extend.
CHANNELS: dict[str, list[str]] = {
    "upi": ["Call 1930 (National Cyber Crime Helpline) now",
            "Call your bank's official customer care and ask them to block and flag the transaction",
            "File a complaint on cybercrime.gov.in (Report Financial Fraud)"],
    "card": ["Block the card in your bank app or via customer care",
             "Call 1930",
             "File a complaint on cybercrime.gov.in and raise a dispute with the card issuer"],
    "investment": ["Call 1930",
                   "Inform your bank / payment app about the transfers",
                   "File a complaint on cybercrime.gov.in; report the app or group to the platform"],
    "impersonation": ["Report the profile to the social media platform",
                      "File a complaint on cybercrime.gov.in",
                      "Warn your contacts that the account is fake"],
    "identity": ["File a complaint on cybercrime.gov.in",
                 "Visit the nearest police station / cyber cell with ID proof",
                 "Lock your Aadhaar biometrics on the official UIDAI site"],
}

CHECKLIST = [
    "Called 1930",
    "Called bank / blocked card or UPI",
    "Changed UPI PIN and passwords",
    "Saved screenshots of chats, SMS and payment",
    "Filed complaint on cybercrime.gov.in",
    "Saved acknowledgement number",
]


def extract_transaction(text: str) -> dict:
    """Pull amount, transaction id, receiver, date and time out of an SMS or OCR text."""
    def first(rx):
        m = rx.search(text)
        return m.group(1) if m else None

    txn = first(TXN_ID_RE) or first(UTR_RE)
    amount = first(AMOUNT_RE)
    return {
        "amount": float(amount.replace(",", "")) if amount else None,
        "transaction_id": txn,
        "receiver": first(UPI_RE),
        "date": first(DATE_RE),
        "time": first(TIME_RE),
    }


def build_complaint(details: dict, fraud_type: str = "upi", language: str = "en") -> dict:
    fraud_type = fraud_type if fraud_type in CHANNELS else "upi"
    name = details.get("name") or "[Your full name]"
    amount = details.get("amount")
    amt = f"Rs. {amount:,.2f}" if amount else "[amount]"
    txn = details.get("transaction_id") or "[transaction / UTR number]"
    receiver = details.get("receiver") or "[receiver UPI ID / account]"
    when = " ".join(x for x in (details.get("date"), details.get("time")) if x) or "[date and time]"
    story = details.get("description") or "[Describe briefly how the scammer contacted you and what they said]"

    if language == "hi":
        body = (
            f"विषय: ऑनलाइन वित्तीय धोखाधड़ी की शिकायत\n\n"
            f"मैं, {name}, यह शिकायत दर्ज करना चाहता/चाहती हूँ। {when} को मेरे साथ धोखाधड़ी हुई और "
            f"मेरे खाते से {amt} {receiver} को भेजे गए। ट्रांज़ैक्शन/UTR नंबर: {txn}।\n\n"
            f"घटना का विवरण: {story}\n\n"
            f"कृपया इस राशि को रोकने और प्राप्तकर्ता खाते पर कार्रवाई करने का अनुरोध है। "
            f"स्क्रीनशॉट और संदेश संलग्न हैं।\n\nभवदीय,\n{name}"
        )
    else:
        body = (
            f"Subject: Complaint regarding online financial fraud\n\n"
            f"I, {name}, wish to report an online financial fraud. On {when}, {amt} was transferred from my "
            f"account to {receiver}. Transaction / UTR number: {txn}.\n\n"
            f"What happened: {story}\n\n"
            f"I request that the amount be put on hold and action be taken against the receiving account. "
            f"Screenshots of the messages and payment are attached as evidence.\n\nSincerely,\n{name}"
        )

    return {
        "fraud_type": fraud_type,
        "next_steps": CHANNELS[fraud_type],
        "complaint_text": body,
        "checklist": [{"item": c, "done": False} for c in CHECKLIST],
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "note": "ScamNet drafts this complaint. You submit it yourself on cybercrime.gov.in or via 1930. "
                "Status you enter here is self-reported, not officially verified.",
    }
