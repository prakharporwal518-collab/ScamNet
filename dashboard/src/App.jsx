import React, { useEffect, useState } from "react";
import { api } from "./api.js";
import Scanner from "./components/Scanner.jsx";
import LiveFeed from "./components/LiveFeed.jsx";
import Rescue from "./components/Rescue.jsx";
import FraudGraph from "./components/FraudGraph.jsx";

const TABS = [
  { id: "scan", label: "Scan a message" },
  { id: "feed", label: "Live phone feed" },
  { id: "rescue", label: "Golden Hour Rescue" },
  { id: "graph", label: "Fraud-ring graph" },
];

export default function App() {
  const [tab, setTab] = useState(() => (TABS.some((t) => "#" + t.id === window.location.hash) ? window.location.hash.slice(1) : "scan"));
  const [online, setOnline] = useState(null);
  const [demoMsg, setDemoMsg] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    fetch("/api/health").then((r) => setOnline(r.ok)).catch(() => setOnline(false));
  }, []);

  async function loadDemo() {
    const r = await api.seedDemo();
    setDemoMsg(`Demo data loaded: ${r.demo_events} messages, ${r.demo_cases} cases`);
    setRefreshKey((k) => k + 1);
  }
  async function clearDemo() {
    await api.clearDemo();
    setDemoMsg("Demo data cleared. Only real data is shown.");
    setRefreshKey((k) => k + 1);
  }

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <svg width="30" height="30" viewBox="0 0 32 32" aria-hidden="true">
            <path d="M16 3l11 4v8c0 7-4.8 12.4-11 14-6.2-1.6-11-7-11-14V7z" fill="#fff" />
            <path d="M11 16l3.5 3.5L21 13" stroke="#1f3a5f" strokeWidth="2.6" fill="none" strokeLinecap="round" />
          </svg>
          <div>
            <div className="brand-name">ScamNet</div>
            <div className="brand-tag">Stop the scam. Trace the money. Catch the network.</div>
          </div>
        </div>
        <div className="topbar-right">
          <span className={`status ${online ? "ok" : online === false ? "down" : ""}`}>
            {online ? "Backend online" : online === false ? "Backend offline" : "Checking…"}
          </span>
          <button className="ghost" onClick={loadDemo}>Load demo data</button>
          <button className="ghost" onClick={clearDemo}>Clear demo</button>
        </div>
      </header>

      {demoMsg && <div className="banner" onClick={() => setDemoMsg("")}>{demoMsg}</div>}

      <nav className="tabs">
        {TABS.map((t) => (
          <button key={t.id} className={tab === t.id ? "tab active" : "tab"} onClick={() => setTab(t.id)}>
            {t.label}
          </button>
        ))}
      </nav>

      <main>
        {tab === "scan" && <Scanner onRescue={() => setTab("rescue")} />}
        {tab === "feed" && <LiveFeed key={refreshKey} />}
        {tab === "rescue" && <Rescue />}
        {tab === "graph" && <FraudGraph key={refreshKey} />}
      </main>

      <footer>
        ScamNet gives risk estimates, not guarantees. It drafts complaints; you submit them on cybercrime.gov.in or via 1930.
      </footer>
    </div>
  );
}
