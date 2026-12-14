"""Fraud-ring graph: links victims to the accounts that received their money.

Real cases add edges victim -> receiver. A receiver account reported by two or more
victims is flagged as a suspected mule account. Demo mode adds synthetic onward
transfers (layering) between mule accounts and a cash-out account so the whole ring
can be shown on stage.
"""
from __future__ import annotations

import random
from collections import defaultdict
from datetime import datetime, timedelta

from . import store

DEMO_MULES = ["quickrefund@ybl", "kyc.helpdesk@okaxis", "prize.claim@paytm", "jobs.task99@ibl"]
DEMO_LAYER = ["acct ••4471 (Bank A)", "acct ••9023 (Bank B)"]
DEMO_CASHOUT = "acct ••1188 (cash-out)"
DEMO_TRANSFERS = [
    ("quickrefund@ybl", DEMO_LAYER[0]),
    ("kyc.helpdesk@okaxis", DEMO_LAYER[0]),
    ("prize.claim@paytm", DEMO_LAYER[1]),
    ("jobs.task99@ibl", DEMO_LAYER[1]),
    (DEMO_LAYER[0], DEMO_CASHOUT),
    (DEMO_LAYER[1], DEMO_CASHOUT),
]


def seed_demo() -> int:
    """Insert synthetic cases (clearly marked as demo). Returns the number added."""
    rng = random.Random(42)
    types = {"quickrefund@ybl": "upi", "kyc.helpdesk@okaxis": "upi", "prize.claim@paytm": "upi",
             "jobs.task99@ibl": "investment"}
    base = datetime.now() - timedelta(days=6)
    n = 0
    plan = [0, 0, 0, 1, 1, 1, 1, 2, 2, 3, 3, 3, 3]
    for i, m in enumerate(plan):
        receiver = DEMO_MULES[m]
        store.add_case(
            fraud_type=types[receiver],
            amount=float(rng.choice([1999, 4999, 7500, 12000, 25000, 49999])),
            transaction_id=str(rng.randrange(10**11, 10**12)),
            receiver=receiver,
            checklist=[],
            is_demo=True,
            created_at=(base + timedelta(hours=11 * i)).isoformat(timespec="seconds"),
        )
        n += 1
    # A one-off receiver that should NOT be flagged
    store.add_case("upi", 850.0, str(rng.randrange(10**11, 10**12)), "single.seller@okhdfc", [], True)
    return n + 1


def build_graph() -> dict:
    cases = store.list_cases(limit=1000)
    nodes: dict[str, dict] = {}
    links: list[dict] = []
    victims_per_account: dict[str, set] = defaultdict(set)
    amount_per_account: dict[str, float] = defaultdict(float)
    has_demo = False

    for c in cases:
        if not c["receiver"]:
            continue
        has_demo = has_demo or c["is_demo"]
        vid = f"victim-{c['id']}"
        nodes[vid] = {"id": vid, "label": f"Victim #{c['id']}", "kind": "victim", "demo": c["is_demo"]}
        acct = c["receiver"].lower()
        victims_per_account[acct].add(vid)
        amount_per_account[acct] += c["amount"] or 0
        links.append({"source": vid, "target": acct, "amount": c["amount"], "kind": "payment"})

    for acct, victims in victims_per_account.items():
        n = len(victims)
        nodes[acct] = {"id": acct, "label": acct, "kind": "mule" if n >= 2 else "account",
                       "victims": n, "total": round(amount_per_account[acct], 2),
                       "risk": min(100, 35 * n)}

    if has_demo:
        for src, dst in DEMO_TRANSFERS:
            if src not in nodes:
                continue
            for acct in (dst,):
                if acct not in nodes:
                    nodes[acct] = {"id": acct, "label": acct,
                                   "kind": "cashout" if acct == DEMO_CASHOUT else "layer",
                                   "victims": 0, "total": 0.0, "risk": 90 if acct == DEMO_CASHOUT else 75,
                                   "demo": True}
            nodes[dst]["total"] = round(nodes[dst]["total"] + nodes[src]["total"], 2)
            links.append({"source": src, "target": dst, "amount": nodes[src]["total"], "kind": "transfer"})

    mules = sorted((n for n in nodes.values() if n["kind"] in ("mule", "layer", "cashout")),
                   key=lambda n: -n["risk"])
    return {
        "nodes": list(nodes.values()),
        "links": links,
        "summary": {
            "victims": sum(1 for n in nodes.values() if n["kind"] == "victim"),
            "suspected_mules": sum(1 for n in nodes.values() if n["kind"] == "mule"),
            "total_reported": round(sum(c["amount"] or 0 for c in cases if c["receiver"]), 2),
            "top_accounts": mules[:5],
        },
    }
