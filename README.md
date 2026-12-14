# ScamNet

**AI-powered fraud prevention and victim assistance for India.**

> *"We don't just detect scams. We stand with you in the first hour after one."*

ScamNet checks real SMS on your phone, warns you about scams and explains *why*. If someone still gets cheated, **Golden Hour Rescue mode** walks them through the first hour: who to call, what to save, and a ready-to-submit complaint in Hindi or English. A **fraud-ring graph** links reported cases to the accounts that received the money, flagging likely mule accounts.

Built for the **TIT Bhopal Hackathon — Finance domain**.

![Scan](docs/screenshots/scan.png)

---

## The problem

Indians lose thousands of crores every year to digital fraud: fake KYC messages, "digital arrest" calls, reward scams and fake UPI collect requests. Most people realise too late, and once money is sent, a panicked victim often doesn't know whom to contact or what details to give.

## What ScamNet does

| Stage | Feature |
|---|---|
| **Detect** | Android app checks every incoming SMS automatically; web app checks any pasted message or link. English, Hindi, Hinglish. |
| **Warn** | Risk score 0–100 with clear reasons and advice; phone notification with **Call 1930** and **I've been scammed** buttons |
| **Rescue** | Golden Hour Rescue: one-tap 1930 call, details pulled from the payment SMS, auto-drafted complaint, WhatsApp alert to a trusted contact |
| **Follow up** | Checklist and acknowledgement number saved with the case |
| **Trace** | Fraud-ring graph: accounts reported by several victims are flagged as suspected mules |

Works with **real data** (your phone's SMS, messages you paste, cases you report) and **demo data** (one click, clearly tagged, one click to remove).

## Screenshots

| Live phone feed | Golden Hour Rescue | Fraud-ring graph |
|---|---|---|
| ![Feed](docs/screenshots/feed.png) | ![Rescue](docs/screenshots/rescue.png) | ![Graph](docs/screenshots/graph.png) |

## Architecture

```
 Android app (real SMS) ──┐                      ┌── Detection engine  (rules, URL analysis)
                          ├──► FastAPI backend ──┼── Rescue engine     (extraction, complaint, checklist)
 React web app ───────────┘          │           └── Graph engine      (mule-account detection)
                                  SQLite (redacted snippets, cases — no OTPs stored)
```

More in [`docs/architecture.md`](docs/architecture.md).

## Tech stack

- **Backend:** Python, FastAPI, SQLite
- **Web app:** React (Vite), d3-force for the graph
- **Android:** Kotlin, platform APIs only (SMS receiver, notifications)
- **Detection:** explainable rule engine (English/Hindi/Hinglish) + URL analysis, with an offline copy on the phone

## Run it

### 1. Backend + web app (laptop)

Needs Python 3.10+.

```bash
git clone https://github.com/prakharporwal518-collab/scamnet.git
cd scamnet/backend
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open **http://localhost:8000**. The web app is already built into `dashboard/dist`, so you don't need Node.js to run it. Click **Load demo data** to fill it with sample messages and cases.

API docs: **http://localhost:8000/docs**

### 2. Android app (phone)

Open the `android` folder in Android Studio, run it on your phone, and enter your laptop's address (e.g. `http://192.168.1.5:8000`). Full steps: [`android/README.md`](android/README.md).

### 3. Editing the web app (optional)

Needs Node.js 18+.

```bash
cd dashboard
npm install
npm run dev        # http://localhost:5173, talks to the backend on :8000
npm run build      # rebuilds dashboard/dist, served by the backend
```

### Tests

```bash
cd backend
pytest -q
```

## Demo script (3 minutes)

1. **Scan:** paste a fake KYC SMS → HIGH risk 100 with reasons.
2. **Real phone:** send a scam-style SMS to the phone → warning notification pops up, and it appears in **Live phone feed**.
3. **Rescue:** tap **I've been scammed** → Call 1930 → paste the debit SMS → **Extract details** → **Prepare my complaint** (Hindi or English).
4. **Trace:** **Fraud-ring graph** → mule accounts light up → "Accounts to freeze first".

Use dummy data on stage only.

## API

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/analyze/message` | Risk score, reasons and advice for a message |
| POST | `/api/analyze/url` | Risk score for one link |
| POST | `/api/events` | Used by the phone: checks an SMS and adds it to the live feed |
| GET | `/api/events` | Live feed |
| POST | `/api/rescue/extract` | Amount, UTR, receiver, date and time from a payment SMS |
| POST | `/api/rescue/complaint` | Next steps, complaint draft (`en`/`hi`), checklist; saves a case |
| GET / PATCH | `/api/cases`, `/api/cases/{id}` | Cases, checklist and acknowledgement number |
| GET | `/api/graph` | Fraud-ring graph and top accounts |
| POST | `/api/demo/seed`, `/api/demo/clear` | Add or remove demo data |

## Privacy and responsible design

- SMS access only with the user's permission; codes and long numbers are masked before saving.
- ScamNet **drafts and guides**; the user submits the complaint on cybercrime.gov.in or via 1930. It never promises money recovery.
- Case status entered by the user is marked *self-reported*.
- A low score is not a guarantee of safety.
- No call recording: Android doesn't allow third-party apps to record calls.

## Roadmap

- [x] Explainable detection API (English, Hindi, Hinglish)
- [x] Android app: real SMS scanning, warnings, offline rules, inbox scan
- [x] Web app: scanner, live phone feed, Golden Hour Rescue, fraud-ring graph
- [x] Complaint drafting in Hindi and English
- [ ] ML classifier trained on a labelled scam SMS dataset
- [ ] OCR for payment screenshots
- [ ] Browser extension for risky websites
- [ ] PostgreSQL and user accounts for multi-user deployment

## Team

| Name | Role |
|---|---|
| Prakhar Porwal | [Role] |
| [Teammate] | [Role] |
| [Teammate] | [Role] |

## License

[MIT](LICENSE)
