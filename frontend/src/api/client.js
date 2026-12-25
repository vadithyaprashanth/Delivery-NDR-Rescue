const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed (${res.status})`);
  }
  return res.json();
}

export const api = {
  login: (email, password) =>
    request("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  getMetrics: () => request("/api/metrics"),
  getAnomalies: () => request("/api/shipments/anomalies"),
  listShipments: (params = {}) => {
    const qs = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v && v !== "all")
    ).toString();
    return request(`/api/shipments${qs ? `?${qs}` : ""}`);
  },
  getTimeline: (awb) => request(`/api/shipments/${awb}/timeline`),
  startShipmentChat: (awb, language = "en") =>
    request(`/api/shipments/${awb}/start?language=${encodeURIComponent(language)}`, {
      method: "POST",
    }),
  createConversation: (payload) =>
    request("/api/conversations", { method: "POST", body: JSON.stringify(payload) }),
  getConversation: (id) => request(`/api/conversations/${id}`),
  sendCustomerMessage: (id, text) =>
    request(`/api/conversations/${id}/messages`, {
      method: "POST",
      body: JSON.stringify({ text }),
    }),
  toggleTakeover: (id, enabled) =>
    request(`/api/conversations/${id}/takeover`, {
      method: "POST",
      body: JSON.stringify({ enabled }),
    }),
  sendOpsReply: (id, text) =>
    request(`/api/conversations/${id}/ops-reply`, {
      method: "POST",
      body: JSON.stringify({ text }),
    }),
  triggerReminder: (id) =>
    request(`/api/conversations/${id}/reminder`, { method: "POST" }),
  listBrands: () => request("/api/brands"),
  updateBrand: (brandId, payload) =>
    request(`/api/brands/${brandId}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  syncTMS: (tmsApiKey) =>
    request("/api/shipments/sync", {
      method: "POST",
      body: JSON.stringify({ tms_api_key: tmsApiKey }),
    }),
  importCsv: async (file) => {
    const content = await file.text();
    return request("/api/shipments/import-csv", {
      method: "POST",
      body: JSON.stringify({ filename: file.name, content }),
    });
  },
  replayWriteback: (awb) =>
    request(`/api/shipments/${encodeURIComponent(awb)}/replay-writeback`, {
      method: "POST",
    }),
};
