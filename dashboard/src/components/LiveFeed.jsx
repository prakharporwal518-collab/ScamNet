import React, { useEffect, useState } from "react";
import { api } from "../api.js";
import { riskClass } from "./RiskCard.jsx";

function timeAgo(iso) {
  const s = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
  if (s < 60) return `${Math.floor(s)}s ago`;
  if (s < 3600) return `${Math.floor(s / 60)}m ago`;
  if (s < 86400) return `${Math.floor(s / 3600)}h ago`;
  return new Date(iso).toLocaleDateString();
}

export default function LiveFeed() {
  const [events, setEvents] = useState([]);
  const [error, setError] = useState("");
  const [open, setOpen] = useState(null);

  useEffect(() => {
    let alive = true;
    const load = () => api.events().then((e) => { if (alive) { setEvents(e); setError(""); } })
      .catch((e) => alive && setError(e.message));
    load();
    const t = setInterval(load, 3000);
    return () => { alive = false; clearInterval(t); };
  }, []);

  const real = events.filter((e) => !e.is_demo);
  const flagged = events.filter((e) => e.risk_level !== "LOW").length;

  return (
    <div>
      <div className="stats">
        <div className="stat"><b>{events.length}</b><span>messages scanned</span></div>
        <div className="stat"><b>{flagged}</b><span>flagged as risky</span></div>
        <div className="stat"><b>{real.length}</b><span>from a real phone</span></div>
      </div>
      <div className="card">
        <div className="row spread">
          <h2>Live phone feed</h2>
          <span className="pulse">Updating every 3 s</span>
        </div>
        <p className="muted">
          Every SMS that arrives on a phone running the ScamNet Android app shows up here. Codes and long numbers
          are masked before saving.
        </p>
        {error && <div className="error">Backend not reachable: {error}</div>}
        {events.length === 0 ? (
          <div className="empty">No messages yet. Install the Android app and send a test SMS, or click "Load demo data".</div>
        ) : (
          <table className="feed">
            <thead><tr><th>Risk</th><th>From</th><th>Message</th><th>Source</th><th>When</th></tr></thead>
            <tbody>
              {events.map((e) => (
                <React.Fragment key={e.id}>
                  <tr className="clickable" onClick={() => setOpen(open === e.id ? null : e.id)}>
                    <td><span className={`pill ${riskClass(e.risk_level)}`}>{e.risk_level} {e.risk_score}</span></td>
                    <td>{e.sender || "—"}</td>
                    <td className="snippet">{e.snippet}</td>
                    <td>{e.is_demo ? <span className="tag demo">demo</span> : <span className="tag real">{e.source}</span>}</td>
                    <td className="muted">{timeAgo(e.created_at)}</td>
                  </tr>
                  {open === e.id && (
                    <tr className="detail"><td colSpan={5}>
                      {e.reasons.length ? <ul>{e.reasons.map((r) => <li key={r}>{r}</li>)}</ul> : "No scam signals found."}
                    </td></tr>
                  )}
                </React.Fragment>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
