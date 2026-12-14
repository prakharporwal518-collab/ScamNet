# ScamNet architecture

## Components

| Component | Responsibility |
|---|---|
| **Android app** | Reads notification previews the user allows (`NotificationListenerService`), sends text to the API, shows warnings, hosts the "I've been scammed" button |
| **Web dashboard** | Case history, complaint drafts, fraud-ring graph for investigation |
| **FastAPI backend** | One API for both clients |
| **Detection engine** | Rules + NLP classifier + URL analysis → risk score, reasons, advice |
| **Rescue engine** | Extracts transaction details, picks reporting channels by fraud type, drafts complaint, tracks checklist |
| **SQLite** (PostgreSQL later) | Case records and redacted event records |

## Detection flow

1. A notification arrives on the phone.
2. The app sends the visible text (no OTPs) to `/api/events`.
3. The detector scores urgency, threats, KYC bait, rewards, credential requests, impersonation, job/investment bait and payment requests, then checks every link.
4. The app shows the risk level with reasons and advice.

## Golden Hour Rescue flow

1. User taps **"I've been scammed"** and picks the fraud type.
2. App shows one-tap calls to **1930** and the bank.
3. User uploads the payment SMS or screenshot (OCR) → `/api/rescue/extract`.
4. `/api/rescue/complaint` returns next steps, a complaint draft (EN/HI) and a checklist.
5. User submits on cybercrime.gov.in and saves the acknowledgement number in the case.

## Fraud-ring graph (dashboard)

Each reported case adds edges *victim → receiver account*. Receiver accounts that appear in several cases, or that forward money onward quickly, are highlighted as likely mule accounts. The hackathon demo uses synthetic transaction data.

## Data and privacy

- Store: redacted 160-character snippet, risk score, categories, timestamp, user feedback, case fields the user enters.
- Never store: OTPs, PINs, passwords (codes and long numbers are masked).
- User-entered case status is labelled *self-reported*.
