import React, { useState } from "react";
import { api } from "../api.js";
import RiskCard from "./RiskCard.jsx";

const EXAMPLES = [
  { label: "Fake KYC (demo)", text: "Dear customer your SBI KYC is pending. Update within 24 hours or your account will be blocked: http://sbi-kyc-update.xyz" },
  { label: "Digital arrest (demo)", text: "This is CBI. Your Aadhaar is linked to a money laundering case. You are under digital arrest. Do not disconnect." },
  { label: "Hinglish (demo)", text: "Aapka account band ho jayega. Turant KYC update karein: http://hdfc-kyc-verify.online" },
  { label: "Normal message", text: "Your order #4521 has been shipped and will arrive by Friday." },
];

export default function Scanner({ onRescue }) {
  const [text, setText] = useState("");
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function scan(t = text) {
    if (!t.trim()) return;
    setBusy(true); setError("");
    try { setResult(await api.analyze(t)); }
    catch (e) { setError(`Could not reach the backend (${e.message}).`); }
    finally { setBusy(false); }
  }

  return (
    <div className="grid two">
      <div className="card">
        <h2>Check any message or link</h2>
        <p className="muted">Paste a real SMS, WhatsApp message, email or link. Works in English, Hindi and Hinglish.</p>
        <textarea
          rows={7}
          value={text}
          placeholder="Paste the suspicious message here…"
          onChange={(e) => setText(e.target.value)}
        />
        <div className="row">
          <button onClick={() => scan()} disabled={busy || !text.trim()}>{busy ? "Checking…" : "Check message"}</button>
          <button className="ghost" onClick={() => { setText(""); setResult(null); }}>Clear</button>
        </div>
        <div className="examples">
          <span className="muted">Try:</span>
          {EXAMPLES.map((ex) => (
            <button key={ex.label} className="chip" onClick={() => { setText(ex.text); scan(ex.text); }}>
              {ex.label}
            </button>
          ))}
        </div>
        {error && <div className="error">{error}</div>}
      </div>
      <div>
        {result ? <RiskCard result={result} onRescue={onRescue} /> : (
          <div className="card empty">
            <p>The risk score, the reasons and what to do will appear here.</p>
          </div>
        )}
      </div>
    </div>
  );
}
