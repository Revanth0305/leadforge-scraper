import { staticFallback } from "./localFallback";
import type {
  AuthResponse,
  CampaignCreatePayload,
  CampaignDetail,
  CampaignSummary,
  CycleEvent,
  ProviderInfo,
  TradeCatalog,
  TradePlanResponse,
  TurnoverTarget,
  UserPublic,
} from "./types";

const BACKEND_URL_STORAGE_KEY = "leadforge_backend_base_url";
const AUTH_TOKEN_STORAGE_KEY = "leadforge_auth_token";
let usingStaticFallback = false;

export function isStaticFallbackActive(): boolean {
  return usingStaticFallback;
}

export function getAuthToken(): string {
  try {
    return localStorage.getItem(AUTH_TOKEN_STORAGE_KEY) || "";
  } catch {
    return "";
  }
}

export function setAuthToken(token: string): void {
  try {
    if (token) {
      localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, token);
    } else {
      localStorage.removeItem(AUTH_TOKEN_STORAGE_KEY);
    }
  } catch {
    // Ignore storage errors
  }
}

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
  usingStaticFallback = false;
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

export class UnauthorizedError extends Error {
  constructor(message = "Authentication required") {
    super(message);
    this.name = "UnauthorizedError";
  }
}

function authHeaders(extra?: HeadersInit): HeadersInit {
  const token = getAuthToken();
  const base: Record<string, string> = {};
  if (token) {
    base["Authorization"] = `Bearer ${token}`;
  }
  if (extra && typeof extra === "object" && !Array.isArray(extra)) {
    return { ...base, ...(extra as Record<string, string>) };
  }
  return base;
}

async function requestJsonStrict<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(apiUrl(path), {
    ...init,
    headers: authHeaders(init?.headers),
  });
  const contentType = res.headers.get("content-type") || "";
  if (res.status === 401) {
    throw new UnauthorizedError("Please sign in to access your campaigns.");
  }
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `HTTP ${res.status}`);
  }
  if (!contentType.includes("application/json")) {
    throw new Error("Backend endpoint did not return JSON.");
  }
  return (await res.json()) as T;
}

async function requestJsonWithFallback<T>(
  path: string,
  init: RequestInit | undefined,
  fallbackFn: () => T
): Promise<T> {
  try {
    const res = await fetch(apiUrl(path), {
      ...init,
      headers: authHeaders(init?.headers),
    });
    const contentType = res.headers.get("content-type") || "";
    if (res.status === 401) {
      usingStaticFallback = false;
      throw new UnauthorizedError("Please sign in to your client account.");
    }
    if (!res.ok) {
      if (res.status === 404 && !getBackendBaseUrl()) {
        usingStaticFallback = true;
        return fallbackFn();
      }
      const text = await res.text();
      throw new Error(text || `HTTP ${res.status}`);
    }
    if (!contentType.includes("application/json")) {
      usingStaticFallback = true;
      return fallbackFn();
    }
    usingStaticFallback = false;
    return (await res.json()) as T;
  } catch (err) {
    if (err instanceof UnauthorizedError) {
      throw err;
    }
    if (!getBackendBaseUrl()) {
      usingStaticFallback = true;
      return fallbackFn();
    }
    throw err instanceof Error ? err : new Error("Unable to reach Backend API URL.");
  }
}

export const api = {
  register: async (payload: {
    email: string;
    password: string;
    name: string;
    company: string;
  }) => {
    const res = await requestJsonStrict<AuthResponse>("/api/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    setAuthToken(res.token);
    return res;
  },
  login: async (payload: { email: string; password: string }) => {
    const res = await requestJsonStrict<AuthResponse>("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    setAuthToken(res.token);
    return res;
  },
  me: () => requestJsonStrict<UserPublic>("/api/auth/me"),
  logout: () => setAuthToken(""),

  listProviders: () =>
    requestJsonWithFallback<ProviderInfo[]>("/api/providers", undefined, () =>
      staticFallback.listProviders()
    ),
  getIntelligenceCatalog: () =>
    requestJsonWithFallback<TradeCatalog>(
      "/api/intelligence/catalog",
      undefined,
      () => staticFallback.getCatalog()
    ),
  previewTradePlan: (payload: {
    state: string;
    verticals: string[];
    tiers: string[];
    turnover_target: TurnoverTarget;
    include_brands: boolean;
    include_hubs: boolean;
    include_experience_centres?: boolean;
    randomize_sentences?: boolean;
    custom_proxies?: string[];
    max_queries?: number;
  }) =>
    requestJsonWithFallback<TradePlanResponse>(
      "/api/intelligence/plan",
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      },
      () => staticFallback.previewTradePlan(payload)
    ),
  listCampaigns: () =>
    requestJsonWithFallback<CampaignSummary[]>(
      "/api/campaigns",
      undefined,
      () => staticFallback.listCampaigns()
    ),
  getCampaign: async (id: string): Promise<CampaignDetail> => {
    if (usingStaticFallback) {
      const local = staticFallback.getCampaign(id);
      if (!local) throw new Error("Campaign not found");
      return local;
    }
    return requestJsonWithFallback<CampaignDetail>(
      `/api/campaigns/${id}`,
      undefined,
      () => {
        const local = staticFallback.getCampaign(id);
        if (!local) throw new Error("Campaign not found");
        return local;
      }
    );
  },
  createCampaign: (payload: CampaignCreatePayload) =>
    requestJsonWithFallback<CampaignSummary>(
      "/api/campaigns",
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      },
      () => staticFallback.createAndRunCampaign(payload).summary
    ),
  deleteCampaign: (id: string) =>
    requestJsonWithFallback<{ deleted: boolean }>(
      `/api/campaigns/${id}`,
      { method: "DELETE" },
      () => {
        staticFallback.deleteCampaign(id);
        return { deleted: true };
      }
    ),
  exportUrl: (id: string, format: "csv" | "json") => {
    const token = encodeURIComponent(getAuthToken());
    return apiUrl(`/api/campaigns/${id}/export?format=${format}&token=${token}`);
  },
  triggerExport: (id: string, format: "csv" | "json") => {
    if (usingStaticFallback) {
      staticFallback.downloadExport(id, format);
      return;
    }
    const token = encodeURIComponent(getAuthToken());
    window.location.href = apiUrl(
      `/api/campaigns/${id}/export?format=${format}&token=${token}`
    );
  },
  subscribeEvents: (
    id: string,
    onEvent: (event: CycleEvent) => void,
    onDone: () => void
  ): (() => void) => {
    if (usingStaticFallback) {
      const detail = staticFallback.getCampaign(id);
      const timer = setTimeout(() => {
        detail?.events.forEach((ev) => onEvent(ev));
        onDone();
      }, 150);
      return () => clearTimeout(timer);
    }

    const token = encodeURIComponent(getAuthToken());
    const es = new EventSource(apiUrl(`/api/campaigns/${id}/events?token=${token}`));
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
