import type {
  CampaignCreatePayload,
  CampaignDetail,
  CampaignSummary,
  CycleEvent,
  ProviderInfo,
  TradeCatalog,
  TradePlanResponse,
  TurnoverTarget,
} from "./types";

const BACKEND_URL_STORAGE_KEY = "leadforge_backend_base_url";

export function getBackendBaseUrl(): string {
  try {
    const stored = localStorage.getItem(BACKEND_URL_STORAGE_KEY)?.trim() || "";
    if (stored) return stored.replace(/\/$/, "");
  } catch {
    // Ignore storage access errors
  }
  return (import.meta.env.VITE_API_BASE_URL || "").trim().replace(/\/$/, "");
}

export function setBackendBaseUrl(url: string): void {
  try {
    const cleaned = url.trim().replace(/\/$/, "");
    if (cleaned) {
      localStorage.setItem(BACKEND_URL_STORAGE_KEY, cleaned);
    } else {
      localStorage.removeItem(BACKEND_URL_STORAGE_KEY);
    }
  } catch {
    // Ignore storage errors
  }
}

function apiUrl(path: string): string {
  return `${getBackendBaseUrl()}${path}`;
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(apiUrl(path), init);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `HTTP ${res.status}`);
  }
  return (await res.json()) as T;
}

export const api = {
  listProviders: () => requestJson<ProviderInfo[]>("/api/providers"),
  getIntelligenceCatalog: () =>
    requestJson<TradeCatalog>("/api/intelligence/catalog"),
  previewTradePlan: (payload: {
    state: string;
    verticals: string[];
    tiers: string[];
    turnover_target: TurnoverTarget;
    include_brands: boolean;
    include_hubs: boolean;
    custom_proxies?: string[];
    max_queries?: number;
  }) =>
    requestJson<TradePlanResponse>("/api/intelligence/plan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  listCampaigns: () => requestJson<CampaignSummary[]>("/api/campaigns"),
  getCampaign: (id: string) => requestJson<CampaignDetail>(`/api/campaigns/${id}`),
  createCampaign: (payload: CampaignCreatePayload) =>
    requestJson<CampaignSummary>("/api/campaigns", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  deleteCampaign: (id: string) =>
    requestJson<{ deleted: boolean }>(`/api/campaigns/${id}`, {
      method: "DELETE",
    }),
  exportUrl: (id: string, format: "csv" | "json") =>
    apiUrl(`/api/campaigns/${id}/export?format=${format}`),
  subscribeEvents: (
    id: string,
    onEvent: (event: CycleEvent) => void,
    onDone: () => void
  ): (() => void) => {
    const es = new EventSource(apiUrl(`/api/campaigns/${id}/events`));
    es.onmessage = (msg) => {
      try {
        const parsed = JSON.parse(msg.data) as CycleEvent;
        onEvent(parsed);
        if (parsed.stage === "complete" || parsed.stage === "error") {
          es.close();
          onDone();
        }
      } catch {
        // Ignore malformed frame
      }
    };
    es.onerror = () => {
      es.close();
      onDone();
    };
    return () => es.close();
  },
};
