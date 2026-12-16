import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  api,
  getAuthToken,
  isStaticFallbackActive,
  UnauthorizedError,
} from "./api";
import { AuthModal } from "./components/AuthModal";
import { CampaignBuilder } from "./components/CampaignBuilder";
import { CampaignHistory } from "./components/CampaignHistory";
import { CycleMonitor } from "./components/CycleMonitor";
import { Header } from "./components/Header";
import { LeadDrawer } from "./components/LeadDrawer";
import { LeadsTable } from "./components/LeadsTable";
import { QueryInspector } from "./components/QueryInspector";
import { SettingsModal } from "./components/SettingsModal";
import type {
  CampaignCreatePayload,
  CampaignDetail,
  CampaignSummary,
  CycleEvent,
  LeadRecord,
  ProviderInfo,
  QueryDetailItem,
  RuntimeApiKeys,
  TradePlanResponse,
  UserPublic,
} from "./types";

const STORAGE_KEY_PREFIX = "leadforge_runtime_api_keys";

const EMPTY_KEYS: RuntimeApiKeys = {
  google_places_api_key: "",
  google_cse_api_key: "",
  google_cse_cx: "",
  serpapi_key: "",
  serper_api_key: "",
};

function keysStorageKey(userId?: string): string {
  return userId ? `${STORAGE_KEY_PREFIX}_${userId}` : STORAGE_KEY_PREFIX;
}

function loadStoredKeys(userId?: string): RuntimeApiKeys {
  try {
    const raw = localStorage.getItem(keysStorageKey(userId));
    return raw ? { ...EMPTY_KEYS, ...JSON.parse(raw) } : EMPTY_KEYS;
  } catch {
    return EMPTY_KEYS;
  }
}

export function App() {
  const [providers, setProviders] = useState<ProviderInfo[]>([]);
  const [campaigns, setCampaigns] = useState<CampaignSummary[]>([]);
  const [activeCampaign, setActiveCampaign] = useState<CampaignDetail | null>(null);
  const [liveEvents, setLiveEvents] = useState<CycleEvent[]>([]);
  const [planPreview, setPlanPreview] = useState<TradePlanResponse | null>(null);
  const [selectedLead, setSelectedLead] = useState<LeadRecord | null>(null);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [authOpen, setAuthOpen] = useState(false);
  const [currentUser, setCurrentUser] = useState<UserPublic | null>(null);
  const [staticMode, setStaticMode] = useState(false);
  const [apiKeys, setApiKeys] = useState<RuntimeApiKeys>(() => loadStoredKeys());
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorBanner, setErrorBanner] = useState<string>("");
  const unsubRef = useRef<(() => void) | null>(null);

  const refreshInitialData = useCallback(async () => {
    try {
      const provList = await api.listProviders();
      setProviders(provList);
      const isStatic = isStaticFallbackActive();
      setStaticMode(isStatic);

      if (!isStatic) {
        if (!getAuthToken()) {
          setCurrentUser(null);
          setCampaigns([]);
          setActiveCampaign(null);
          setAuthOpen(true);
          return;
        }
        try {
          const user = await api.me();
          setCurrentUser(user);
          setApiKeys(loadStoredKeys(user.id));
        } catch (err) {
          if (err instanceof UnauthorizedError) {
            api.logout();
            setCurrentUser(null);
            setAuthOpen(true);
            return;
          }
        }
      }

      const campList = await api.listCampaigns();
      setCampaigns(campList);
      if (campList.length > 0) {
        const detail = await api.getCampaign(campList[0].id);
        setActiveCampaign(detail);
        setLiveEvents(detail.events);
      }
    } catch (err) {
      if (err instanceof UnauthorizedError) {
        setAuthOpen(true);
        return;
      }
      setErrorBanner(
        err instanceof Error ? err.message : "Unable to reach LeadForge backend."
      );
    }
  }, []);

  useEffect(() => {
    refreshInitialData();
    return () => {
      unsubRef.current?.();
    };
  }, [refreshInitialData]);

  const subscribeToCampaign = (id: string) => {
    unsubRef.current?.();
    setLiveEvents([]);
    unsubRef.current = api.subscribeEvents(
      id,
      (event) => {
        setLiveEvents((prev) => {
          const exists = prev.some(
            (e) =>
              e.timestamp === event.timestamp &&
              e.stage === event.stage &&
              e.message === event.message
          );
          return exists ? prev : [...prev, event];
        });
      },
      async () => {
        try {
          const [detail, campList] = await Promise.all([
            api.getCampaign(id),
            api.listCampaigns(),
          ]);
          setActiveCampaign(detail);
          setLiveEvents(detail.events);
          setCampaigns(campList);
        } catch {
          // Ignore refresh error
        }
      }
    );
  };

  const handleSelectCampaign = async (id: string) => {
    unsubRef.current?.();
    setErrorBanner("");
    try {
      const detail = await api.getCampaign(id);
      setActiveCampaign(detail);
      setLiveEvents(detail.events);
      if (detail.status === "queued" || detail.status === "running") {
        subscribeToCampaign(id);
      }
    } catch (err) {
      if (err instanceof UnauthorizedError) {
        setAuthOpen(true);
        return;
      }
      setErrorBanner(err instanceof Error ? err.message : "Failed to load campaign.");
    }
  };

  const handleLaunch = async (payload: CampaignCreatePayload) => {
    setIsSubmitting(true);
    setErrorBanner("");
    try {
      const created = await api.createCampaign(payload);
      setCampaigns((prev) => [created, ...prev]);
      setActiveCampaign({ ...created, leads: [], events: [] });
      subscribeToCampaign(created.id);
    } catch (err) {
      if (err instanceof UnauthorizedError) {
        setAuthOpen(true);
      } else {
        setErrorBanner(
          err instanceof Error ? err.message : "Failed to launch campaign."
        );
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await api.deleteCampaign(id);
      setCampaigns((prev) => prev.filter((c) => c.id !== id));
      if (activeCampaign?.id === id) {
        setActiveCampaign(null);
        setLiveEvents([]);
      }
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Failed to delete campaign.");
    }
  };

  const handleSaveKeys = (keys: RuntimeApiKeys) => {
    setApiKeys(keys);
    localStorage.setItem(keysStorageKey(currentUser?.id), JSON.stringify(keys));
    setErrorBanner("");
    refreshInitialData();
  };

  const handleAuthSuccess = (user: UserPublic) => {
    setCurrentUser(user);
    setAuthOpen(false);
    setApiKeys(loadStoredKeys(user.id));
    setErrorBanner("");
    refreshInitialData();
  };

  const handleLogout = () => {
    api.logout();
    setCurrentUser(null);
    setCampaigns([]);
    setActiveCampaign(null);
    setLiveEvents([]);
    setAuthOpen(true);
  };

  const hasCustomKeys = Boolean(
    apiKeys.serper_api_key ||
      apiKeys.google_places_api_key ||
      apiKeys.google_cse_api_key ||
      apiKeys.serpapi_key
  );

  const inspectorData = useMemo(() => {
    const matrixDone = liveEvents.find(
      (ev) => ev.cycle === 1 && ev.stage === "matrix" && ev.status === "done"
    );
    const runQueries = matrixDone?.stats?.queries as QueryDetailItem[] | undefined;
    const adaptiveEvents = liveEvents.filter(
      (ev) => ev.cycle === 2 && Array.isArray(ev.stats?.adaptive_queries)
    );
    const adaptiveQueries = adaptiveEvents.flatMap(
      (ev) => (ev.stats?.adaptive_queries as QueryDetailItem[]) ?? []
    );

    if (runQueries && runQueries.length > 0) {
      const citiesObj = matrixDone?.stats?.cities_by_tier as
        | Record<string, string[]>
        | undefined;
      const cityCount = citiesObj
        ? Object.values(citiesObj).reduce((s, arr) => s + arr.length, 0)
        : 0;
      return {
        queries: [...runQueries, ...adaptiveQueries],
        scaleProxies: planPreview?.scale_proxies ?? [],
        hubCount: Number(matrixDone?.stats?.hubs_count ?? 0),
        cityCount,
        isFromRun: true,
      };
    }

    const previewCityCount = planPreview
      ? Object.values(planPreview.cities_by_tier).reduce((s, arr) => s + arr.length, 0)
      : 0;
    return {
      queries: planPreview?.queries_detail ?? [],
      scaleProxies: planPreview?.scale_proxies ?? [],
      hubCount: planPreview?.hubs.length ?? 0,
      cityCount: previewCityCount,
      isFromRun: false,
    };
  }, [liveEvents, planPreview]);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Header
        hasCustomKeys={hasCustomKeys}
        isStaticMode={staticMode}
        currentUser={currentUser}
        onOpenSettings={() => setSettingsOpen(true)}
        onOpenAuth={() => setAuthOpen(true)}
        onLogout={handleLogout}
      />

      <main className="mx-auto max-w-[1440px] px-4 py-6 sm:px-6">
        {errorBanner && (
          <div className="mb-4 rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-xs text-rose-200">
            {errorBanner}
          </div>
        )}

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <div className="space-y-6 lg:col-span-4">
            <CampaignBuilder
              providers={providers}
              apiKeys={apiKeys}
              isSubmitting={isSubmitting}
              onLaunch={handleLaunch}
              onOpenSettings={() => setSettingsOpen(true)}
              onPlanPreviewChange={setPlanPreview}
            />
            <CampaignHistory
              campaigns={campaigns}
              activeId={activeCampaign?.id}
              onSelect={handleSelectCampaign}
              onDelete={handleDelete}
            />
          </div>

          <div className="space-y-6 lg:col-span-8">
            <CycleMonitor
              campaignName={activeCampaign?.name}
              status={activeCampaign?.status}
              events={liveEvents}
            />
            <QueryInspector
              queries={inspectorData.queries}
              scaleProxies={inspectorData.scaleProxies}
              hubCount={inspectorData.hubCount}
              cityCount={inspectorData.cityCount}
              isFromRun={inspectorData.isFromRun}
            />
            <LeadsTable
              campaignId={activeCampaign?.id}
              leads={activeCampaign?.leads ?? []}
              onSelectLead={setSelectedLead}
            />
          </div>
        </div>
      </main>

      <LeadDrawer lead={selectedLead} onClose={() => setSelectedLead(null)} />
      <SettingsModal
        open={settingsOpen}
        apiKeys={apiKeys}
        onSave={handleSaveKeys}
        onClose={() => setSettingsOpen(false)}
      />
      <AuthModal
        open={authOpen}
        onSuccess={handleAuthSuccess}
        onClose={() => setAuthOpen(false)}
      />
    </div>
  );
}

export default App;
