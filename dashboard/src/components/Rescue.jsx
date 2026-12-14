import React, { useState } from "react";
import { api } from "../api.js";

const FRAUD_TYPES = [
  { id: "upi", label: "UPI / bank transfer" },
  { id: "card", label: "Credit / debit card" },
  { id: "investment", label: "Fake job or investment" },
  { id: "impersonation", label: "Social media impersonation" },
  { id: "identity", label: "Identity / document misuse" },
];

const SAMPLE_EVIDENCE =
  "Rs.4,999.00 debited from A/c XX1234 to quickrefund@ybl on 12-12-2026 18:42. UTR 634512987654";

export default function Rescue() {
  const [started, setStarted] = useState(false);
  const [form, setForm] = useState({
    fraud_type: "upi", language: "en", name: "", description: "", evidence_text: "",
    amount: "", transaction_id: "", receiver: "",
  });
  const [result, setResult] = useState(null);
  const [checklist, setChecklist] = useState([]);
  const [ack, setAck] = useState("");
  const [ackSaved, setAckSaved] = useState(false);
  const [contact, setContact] = useState("");
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState("");

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  async function extract() {
    if (!form.evidence_text.trim()) return;
    const d = await api.extract(form.evidence_text);
    setForm((f) => ({
      ...f,
      amount: d.amount ?? f.amount,
      transaction_id: d.transaction_id ?? f.transaction_id,
      receiver: d.receiver ?? f.receiver,
    }));
  }

  async function generate() {
    setBusy(true); setError("");
    try {
      const body = { ...form, amount: form.amount === "" ? null : Number(form.amount) };
      const r = await api.complaint(body);
      setResult(r);
      setChecklist(r.checklist);
      setAckSaved(false);
    } catch (e) {
      setError(`Could not reach the backend (${e.message}).`);
    } finally { setBusy(false); }
  }

  async function toggle(i) {
    const next = checklist.map((c, j) => (j === i ? { ...c, done: !c.done } : c));
    setChecklist(next);
    if (result?.case_id) await api.updateCase(result.case_id, { checklist: next });
  }

  async function saveAck() {
    if (result?.case_id && ack.trim()) {
      await api.updateCase(result.case_id, { ack_number: ack.trim() });
      setAckSaved(true);
    }
  }

  function copy() {
    navigator.clipboard?.writeText(result.complaint_text);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  const done = checklist.filter((c) => c.done).length;
  const waText = encodeURIComponent(
    "I have been cheated in an online fraud and am reporting it now on 1930 and with my bank. Please call me when you can."
  );
  const waNumber = contact.replace(/\D/g, "").replace(/^(\d{10})$/, "91$1");

  if (!started) {
    return (
      <div className="rescue-hero card">
        <h2>Golden Hour Rescue</h2>
        <p>
          If you've just lost money, the first hour matters most. ScamNet tells you who to call, pulls the details out of
          your payment message and drafts your complaint.
        </p>
        <button className="sos" onClick={() => setStarted(true)}>I've been scammed</button>
        <p className="muted small">ScamNet helps you report faster. It cannot promise your money will be recovered.</p>
      </div>
    );
  }

  return (
    <div className="grid two">
      <div>
        <div className="card urgent">
          <h3>1. Call right now</h3>
          <div className="row wrap">
            <a className="callbtn" href="tel:1930">Call 1930 (Cyber Crime Helpline)</a>
          </div>
          <p className="small">
            Then call your bank using the number on the back of your card or in your bank's official app, and ask them to
            block your card / UPI and flag this transaction.
          </p>
        </div>

        <div className="card">
          <h3>2. Tell us what happened</h3>
          <label>Type of fraud
            <select value={form.fraud_type} onChange={set("fraud_type")}>
              {FRAUD_TYPES.map((t) => <option key={t.id} value={t.id}>{t.label}</option>)}
            </select>
          </label>
          <div className="row">
            <label className="grow">Your name
              <input value={form.name} onChange={set("name")} placeholder="Full name" />
            </label>
            <label>Language
              <select value={form.language} onChange={set("language")}>
                <option value="en">English</option>
                <option value="hi">हिंदी</option>
              </select>
            </label>
          </div>
          <label>What happened (short)
            <textarea rows={3} value={form.description} onChange={set("description")}
              placeholder="e.g. Got a call saying my KYC expired, they sent a link and I paid…" />
          </label>
          <label>Payment SMS or text from the screenshot
            <textarea rows={3} value={form.evidence_text} onChange={set("evidence_text")}
              placeholder="Paste the debit SMS here" />
          </label>
          <div className="row wrap">
            <button className="ghost" onClick={extract} disabled={!form.evidence_text.trim()}>Extract details</button>
            <button className="chip" onClick={() => setForm({ ...form, evidence_text: SAMPLE_EVIDENCE })}>Use sample (demo)</button>
          </div>
          <div className="row">
            <label className="grow">Amount (₹)<input value={form.amount} onChange={set("amount")} /></label>
            <label className="grow">Transaction / UTR<input value={form.transaction_id} onChange={set("transaction_id")} /></label>
          </div>
          <label>Receiver UPI ID / account<input value={form.receiver} onChange={set("receiver")} /></label>
          <button onClick={generate} disabled={busy}>{busy ? "Preparing…" : "Prepare my complaint"}</button>
          {error && <div className="error">{error}</div>}
        </div>
      </div>

      <div>
        {!result ? (
          <div className="card empty"><p>Your next steps, complaint draft and checklist will appear here.</p></div>
        ) : (
          <>
            <div className="card">
              <h3>3. Where to report</h3>
              <ol>{result.next_steps.map((s) => <li key={s}>{s}</li>)}</ol>
            </div>
            <div className="card">
              <div className="row spread">
                <h3>4. Your complaint draft</h3>
                <button className="small" onClick={copy}>{copied ? "Copied" : "Copy"}</button>
              </div>
              <pre className="complaint">{result.complaint_text}</pre>
              <a className="linkbtn" href="https://cybercrime.gov.in" target="_blank" rel="noreferrer">
                Open cybercrime.gov.in to submit
              </a>
            </div>
            <div className="card">
              <h3>5. Tell someone you trust</h3>
              <div className="row">
                <input className="grow" value={contact} onChange={(e) => setContact(e.target.value)}
                  placeholder="Family member's mobile number" />
                <a className={`linkbtn ${waNumber.length < 11 ? "disabled" : ""}`}
                  href={waNumber.length >= 11 ? `https://wa.me/${waNumber}?text=${waText}` : undefined}
                  target="_blank" rel="noreferrer">Send on WhatsApp</a>
              </div>
            </div>
            <div className="card">
              <div className="row spread">
                <h3>6. Checklist</h3>
                <span className="muted">{done}/{checklist.length} done</span>
              </div>
              <div className="progress"><div style={{ width: `${(100 * done) / Math.max(1, checklist.length)}%` }} /></div>
              {checklist.map((c, i) => (
                <label key={c.item} className="check">
                  <input type="checkbox" checked={c.done} onChange={() => toggle(i)} /> {c.item}
                </label>
              ))}
              <div className="row">
                <input className="grow" value={ack} onChange={(e) => { setAck(e.target.value); setAckSaved(false); }}
                  placeholder="Acknowledgement number from cybercrime.gov.in" />
                <button className="small" onClick={saveAck}>{ackSaved ? "Saved" : "Save"}</button>
              </div>
              <p className="muted small">{result.note}</p>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
