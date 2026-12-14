import React, { useEffect, useMemo, useState } from "react";
import { forceSimulation, forceLink, forceManyBody, forceCollide, forceY } from "d3-force";
import { api } from "../api.js";

const W = 820, H = 520;
const STYLE = {
  victim: { fill: "#8aa4c8", r: 7, label: "Victim" },
  account: { fill: "#b8bec7", r: 9, label: "Receiver (single report)" },
  mule: { fill: "#f08c2e", r: 14, label: "Suspected mule" },
  layer: { fill: "#d9532c", r: 14, label: "Layering account" },
  cashout: { fill: "#a3171b", r: 17, label: "Cash-out account" },
};
const rupee = (n) => "₹" + Number(n || 0).toLocaleString("en-IN");

function layout(data) {
  const nodes = data.nodes.map((n) => ({ ...n }));
  const links = data.links.map((l) => ({ ...l }));
  const depth = { victim: 0, account: 1, mule: 1, layer: 2, cashout: 3 };
  const cols = [70, 300, 540, 740];
  nodes.forEach((n) => { n.fx = cols[depth[n.kind]]; });
  const sim = forceSimulation(nodes)
    .force("link", forceLink(links).id((d) => d.id).distance(60).strength(0.15))
    .force("charge", forceManyBody().strength(-60))
    .force("y", forceY(H / 2).strength(0.06))
    .force("collide", forceCollide((d) => STYLE[d.kind].r + (d.kind === "victim" ? 4 : 18)))
    .stop();
  for (let i = 0; i < 400; i++) sim.tick();
  nodes.forEach((n) => { n.x = n.fx; n.y = Math.max(34, Math.min(H - 28, n.y)); });
  // Line victims up in the same order as the accounts they paid, so edges don't cross.
  const target = {};
  links.forEach((l) => { if (l.source.kind === "victim") target[l.source.id] = l.target; });
  const victims = nodes.filter((n) => n.kind === "victim").sort((a, b) => target[a.id].y - target[b.id].y);
  const step = Math.min(24, (H - 70) / Math.max(1, victims.length));
  const top = H / 2 - (step * (victims.length - 1)) / 2;
  victims.forEach((v, i) => { v.y = top + i * step; });
  return { nodes, links };
}

export default function FraudGraph() {
  const [data, setData] = useState(null);
  const [hover, setHover] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => { api.graph().then(setData).catch((e) => setError(e.message)); }, []);
  const g = useMemo(() => (data ? layout(data) : null), [data]);

  if (error) return <div className="card error">Backend not reachable: {error}</div>;
  if (!g) return <div className="card empty">Loading graph…</div>;

  const s = data.summary;
  return (
    <div>
      <div className="stats">
        <div className="stat"><b>{s.victims}</b><span>reported cases</span></div>
        <div className="stat"><b>{s.suspected_mules}</b><span>suspected mule accounts</span></div>
        <div className="stat"><b>{rupee(s.total_reported)}</b><span>total reported loss</span></div>
      </div>
      <div className="grid graph-layout">
        <div className="card">
          <h2>Fraud-ring graph</h2>
          <p className="muted">
            Each case links a victim to the account that received the money. Accounts reported by two or more victims are
            flagged as suspected mules{g.nodes.some((n) => n.kind === "cashout") ? "; demo data also shows onward transfers to a cash-out account" : ""}.
          </p>
          {g.nodes.length === 0 ? (
            <div className="empty">No cases yet. Report a case in Golden Hour Rescue, or click "Load demo data".</div>
          ) : (
            <svg viewBox={`0 0 ${W} ${H}`} className="graph">
              <defs>
                <marker id="arrow" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="6" markerHeight="6" orient="auto">
                  <path d="M0,0 L10,5 L0,10 z" fill="#9aa3ad" />
                </marker>
              </defs>
              {["Victims", "Receiving accounts", "Layering", "Cash-out"].map((t, i) => (
                <text key={t} x={[70, 300, 540, 740][i]} y={16} textAnchor="middle" className="colhead">{t}</text>
              ))}
              {g.links.map((l, i) => {
                const tr = STYLE[l.target.kind].r + 2;
                const dx = l.target.x - l.source.x, dy = l.target.y - l.source.y;
                const len = Math.hypot(dx, dy) || 1;
                return (
                  <line key={i} x1={l.source.x} y1={l.source.y}
                    x2={l.target.x - (dx / len) * tr} y2={l.target.y - (dy / len) * tr}
                    className={l.kind === "transfer" ? "edge transfer" : "edge"} markerEnd="url(#arrow)" />
                );
              })}
              {g.nodes.map((n) => (
                <g key={n.id} transform={`translate(${n.x},${n.y})`}
                  onMouseEnter={() => setHover(n)} onMouseLeave={() => setHover(null)} className="node">
                  <circle r={STYLE[n.kind].r} fill={STYLE[n.kind].fill} />
                  {n.kind !== "victim" && n.kind !== "account" && (
                    <text y={STYLE[n.kind].r + 13} textAnchor="middle">{n.label}</text>
                  )}
                </g>
              ))}
            </svg>
          )}
          <div className="legend">
            {Object.entries(STYLE).map(([k, v]) => (
              <span key={k}><i style={{ background: v.fill }} />{v.label}</span>
            ))}
          </div>
        </div>
        <div>
          <div className="card">
            <h3>{hover ? hover.label : "Hover a node"}</h3>
            {hover ? (
              hover.kind === "victim" ? <p className="muted">A reported case.</p> : (
                <ul className="plain">
                  <li>Type: <b>{STYLE[hover.kind].label}</b></li>
                  <li>Victims linked: <b>{hover.victims || "— (receives from other accounts)"}</b></li>
                  <li>Money received: <b>{rupee(hover.total)}</b></li>
                  <li>Risk: <b>{hover.risk}/100</b></li>
                </ul>
              )
            ) : <p className="muted">See how much each account received and how many victims it is linked to.</p>}
          </div>
          <div className="card">
            <h3>Accounts to freeze first</h3>
            {s.top_accounts.length === 0 ? <p className="muted">None flagged yet.</p> : (
              <table className="mini">
                <thead><tr><th>Account</th><th>Victims</th><th>Risk</th></tr></thead>
                <tbody>
                  {s.top_accounts.map((a) => (
                    <tr key={a.id}><td>{a.label}</td><td>{a.victims || "—"}</td><td>{a.risk}</td></tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
