"""Scam detection engine: explainable rule-based scoring for SMS, links and payment requests.

The rules give a transparent baseline. An ML classifier can be added later and its
probability blended into the final score (see `combine_with_model`).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from urllib.parse import urlparse

URL_RE = re.compile(r"(https?://[^\s]+|www\.[^\s]+|\b[a-z0-9-]+\.(?:xyz|top|click|link|info|online|site|live|in|com)\b[^\s]*)", re.I)
UPI_ID_RE = re.compile(r"\b[\w.\-]{2,}@[a-z]{2,}\b", re.I)
AMOUNT_RE = re.compile(r"(?:rs\.?|inr|₹)\s?([\d,]+(?:\.\d+)?)", re.I)

# (category, weight, reason, patterns). Patterns cover English, Hindi and Hinglish.
RULES: list[tuple[str, int, str, list[str]]] = [
    ("urgency", 15, "Creates urgency or pressure to act fast",
     [r"\burgent\b", r"\bimmediately\b", r"\bwithin \d+ ?(hours|hrs|minutes|mins)\b", r"\blast chance\b",
      r"\btoday only\b", r"turant", r"jaldi", r"तुरंत", r"abhi"]),
    ("threat", 20, "Threatens account block, arrest or legal action",
     [r"\bblock(ed)?\b", r"\bsuspend(ed)?\b", r"\barrest\b", r"digital arrest", r"\bfir\b", r"legal action",
      r"\bdeactivat", r"disconnect", r"money laundering", r"band ho jayega", r"बंद"]),
    ("kyc", 20, "Asks for KYC / PAN / Aadhaar update",
     [r"\bkyc\b", r"\bpan\b.*\bupdate\b", r"aadhaar", r"aadhar", r"re-?verify"]),
    ("reward", 20, "Promises an unexpected prize, refund or cashback",
     [r"\bwon\b", r"\bwinner\b", r"\blottery\b", r"\bprize\b", r"\bcashback\b", r"\breward\b",
      r"\brefund\b", r"\bjackpot\b", r"inaam", r"इनाम"]),
    ("credentials", 25, "Asks for OTP, PIN, password or card details",
     [r"\botp\b", r"\bpin\b", r"\bcvv\b", r"\bpassword\b", r"card (number|details)", r"share (the )?code"]),
    ("impersonation", 15, "Claims to be a bank, police, courier or government body",
     [r"\bsbi\b", r"\bhdfc\b", r"\bicici\b", r"\brbi\b", r"\bcbi\b", r"customs", r"courier", r"fedex",
      r"income tax", r"trai", r"police", r"electricity (bill|board)", r"bijli", r"\bofficer\b"]),
    ("job_investment", 30, "Offers easy money, jobs or guaranteed returns",
     [r"work from home", r"part[- ]time job", r"earn (rs\.?|₹)?\s?\d+", r"guaranteed (return|profit)",
      r"double your money", r"\btask\b.*\bpay", r"telegram", r"earn .* daily"]),
    ("payment_request", 20, "Asks you to pay, scan a QR or approve a collect request",
     [r"\bpay (now|rs|₹)", r"scan (the )?qr", r"collect request", r"approve (the )?request",
      r"processing fee", r"registration fee", r"\bupi pin\b"]),
]

SUSPICIOUS_TLDS = {"xyz", "top", "click", "link", "online", "site", "live", "info", "buzz", "rest"}
SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "cutt.ly", "rb.gy"}
BRAND_WORDS = {"sbi", "hdfc", "icici", "paytm", "phonepe", "gpay", "amazon", "flipkart", "rbi", "kyc", "bank"}


@dataclass
class Detection:
    risk_score: int
    risk_level: str
    reasons: list[str] = field(default_factory=list)
    categories: list[str] = field(default_factory=list)
    urls: list[str] = field(default_factory=list)
    advice: list[str] = field(default_factory=list)


def analyze_url(url: str) -> tuple[int, list[str]]:
    """Score a single URL. Returns (points, reasons)."""
    reasons: list[str] = []
    points = 0
    u = url if url.lower().startswith("http") else "http://" + url
    host = (urlparse(u).hostname or "").lower()
    if not host:
        return 0, reasons
    tld = host.rsplit(".", 1)[-1]
    if re.fullmatch(r"[\d.]+", host):
        points += 25; reasons.append(f"Link uses a raw IP address ({host})")
    if host in SHORTENERS:
        points += 15; reasons.append(f"Link is hidden behind a URL shortener ({host})")
    if tld in SUSPICIOUS_TLDS:
        points += 15; reasons.append(f"Link uses a high-risk domain ending (.{tld})")
    brand_hits = [b for b in BRAND_WORDS if b in host]
    if brand_hits and not any(host.endswith(d) for d in ("sbi.co.in", "hdfcbank.com", "icicibank.com",
                                                          "paytm.com", "phonepe.com", "amazon.in",
                                                          "flipkart.com", "rbi.org.in")):
        points += 25; reasons.append(f"Link imitates a known brand ({', '.join(brand_hits)}) on an unofficial domain")
    if host.count("-") >= 2 or len(host) > 35:
        points += 10; reasons.append("Link domain looks auto-generated or unusually long")
    if u.lower().startswith("http://"):
        points += 5
    return points, reasons


def level_for(score: int) -> str:
    if score >= 70:
        return "HIGH"
    if score >= 30:
        return "MEDIUM"
    return "LOW"


def analyze_message(text: str) -> Detection:
    """Analyze an SMS / chat message / payment request and explain the risk."""
    lower = text.lower()
    score = 0
    reasons: list[str] = []
    categories: list[str] = []

    for category, weight, reason, patterns in RULES:
        if any(re.search(p, lower) for p in patterns):
            score += weight
            reasons.append(reason)
            categories.append(category)

    urls = [m.group(0).rstrip(".,)") for m in URL_RE.finditer(text)]
    for url in urls:
        pts, url_reasons = analyze_url(url)
        score += pts
        reasons.extend(url_reasons)
    if urls and "credentials" not in categories and score > 0:
        score += 5

    # Combinations that are very typical of real scams
    if {"threat", "kyc"} <= set(categories) or {"reward", "payment_request"} <= set(categories):
        score += 10

    score = max(0, min(100, score))
    det = Detection(risk_score=score, risk_level=level_for(score), reasons=reasons,
                    categories=categories, urls=urls)
    det.advice = advice_for(det)
    return det


def advice_for(det: Detection) -> list[str]:
    if det.risk_level == "LOW":
        return ["No strong scam signals found. Still, never share OTPs or PINs with anyone."]
    tips = ["Do not click the link or reply to the sender."]
    if "credentials" in det.categories or "kyc" in det.categories:
        tips.append("Never share OTP, UPI PIN, CVV or passwords. Banks never ask for them.")
    if "payment_request" in det.categories:
        tips.append("Do not scan QR codes or approve collect requests to *receive* money; that sends money.")
    if "impersonation" in det.categories or "threat" in det.categories:
        tips.append("Verify by calling the official number from the organisation's website, not the one in the message.")
    tips.append("If you already paid, open Golden Hour Rescue and call 1930 immediately.")
    return tips


def combine_with_model(rule_score: int, model_probability: float, weight: float = 0.5) -> int:
    """Blend the rule score with an ML model's scam probability (0..1)."""
    return round((1 - weight) * rule_score + weight * model_probability * 100)
