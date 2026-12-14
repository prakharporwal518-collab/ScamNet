async function request(path, options = {}) {
  const res = await fetch(`/api${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
    body: options.body ? JSON.stringify(options.body) : undefined,
  });
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return res.json();
}

export const api = {
  analyze: (text) => request("/analyze/message", { method: "POST", body: { text, source: "web" } }),
  events: () => request("/events?limit=40"),
  complaint: (body) => request("/rescue/complaint", { method: "POST", body }),
  extract: (text) => request("/rescue/extract", { method: "POST", body: { text } }),
  updateCase: (id, body) => request(`/cases/${id}`, { method: "PATCH", body }),
  graph: () => request("/graph"),
  seedDemo: () => request("/demo/seed", { method: "POST" }),
  clearDemo: () => request("/demo/clear", { method: "POST" }),
};
