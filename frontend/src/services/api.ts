const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("crisissense_token");
}

export function setToken(token: string) {
  if (typeof window !== "undefined") {
    localStorage.setItem("crisissense_token", token);
  }
}

export function clearToken() {
  if (typeof window !== "undefined") {
    localStorage.removeItem("crisissense_token");
  }
}

async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "API request failed");
  }
  return res.json();
}

export const api = {
  login: (username: string, password: string) =>
    apiFetch<{ access_token: string; role: string; username: string }>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),
  register: (payload: { full_name: string; username: string; email: string; password: string }) =>
    apiFetch<{ username: string; email: string; role: string; message: string }>("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getOverview: () => apiFetch<import("@/types").AnalyticsOverview>("/api/v1/analytics/overview"),
  getQueue: () => apiFetch<Record<string, import("@/types").Incident[]>>("/api/v1/incidents/queue"),
  getIncidents: (params = "") =>
    apiFetch<{ total: number; items: import("@/types").Incident[] }>(`/api/v1/incidents${params}`),
  processReport: (message: string, source_channel = "web") =>
    apiFetch("/api/v1/reports/process", {
      method: "POST",
      body: JSON.stringify({ message, source_channel }),
    }),
  confirmIncident: (id: string, notes?: string) =>
    apiFetch(`/api/v1/incidents/${id}/confirm`, {
      method: "POST",
      body: JSON.stringify({ notes }),
    }),
  rejectIncident: (id: string, reason: string) =>
    apiFetch(`/api/v1/incidents/${id}/reject`, {
      method: "POST",
      body: JSON.stringify({ reason }),
    }),
  editIncident: (id: string, payload: Record<string, unknown>) =>
    apiFetch(`/api/v1/incidents/${id}/edit`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getResourceSuggestions: () =>
    apiFetch<{ disclaimer: string; items: import("@/types").ResourceSuggestion[] }>(
      "/api/v1/resources/suggestions"
    ),
  getTrustMetrics: () => apiFetch<import("@/types").TrustMetrics>("/api/v1/trust/metrics"),
  startSimulation: () => apiFetch("/api/v1/simulation/start", { method: "POST" }),
  pauseSimulation: () => apiFetch("/api/v1/simulation/pause", { method: "POST" }),
  resetSimulation: () => apiFetch("/api/v1/simulation/reset", { method: "POST" }),
};
