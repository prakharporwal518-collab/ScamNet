import React from "react";

export function riskClass(level) {
  return level === "HIGH" ? "high" : level === "MEDIUM" ? "medium" : "low";
}

export default function RiskCard({ result, onRescue }) {
  if (!result) return null;
  const cls = riskClass(result.risk_level);
  return (
    <div className={`card risk ${cls}`}>
      <div className="risk-head">
        <div className={`gauge ${cls}`} style={{ "--p": result.risk_score }}>
          <span>{result.risk_score}</span>
        </div>
        <div>
          <div className="risk-level">{result.risk_level} RISK</div>
          <div className="muted">
            {result.risk_level === "LOW" ? "No strong scam signals found" : "This looks like a scam"}
          </div>
        </div>
      </div>
      {result.reasons?.length > 0 && (
        <>
          <h4>Why</h4>
          <ul className="reasons">
            {result.reasons.map((r) => <li key={r}>{r}</li>)}
          </ul>
        </>
      )}
      <h4>What to do</h4>
      <ul className="advice">
        {result.advice.map((a) => <li key={a}>{a}</li>)}
      </ul>
      {result.risk_level !== "LOW" && onRescue && (
        <button className="danger small" onClick={onRescue}>Already paid? Open Golden Hour Rescue</button>
      )}
    </div>
  );
}
