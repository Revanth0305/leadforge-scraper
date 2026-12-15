import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api } from "./api";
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
} from "./types";

const STORAGE_KEY = "leadforge_runtime_api_keys";

const EMPTY_KEYS: RuntimeApiKeys = {
  google_places_api_key: "",
  google_cse_api_key: "",
  google_cse_cx: "",
  serpapi_key: "",
};

function loadStoredKeys(): RuntimeApiKeys {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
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
  const [apiKeys, setApiKeys] = useState<RuntimeApiKeys>(loadStoredKeys);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorBanner, setErrorBanner] = useState<string>("");
  const unsubRef = useRef<(() => void) | null>(null);

  const refreshInitialData = useCallback(async () => {
    try {
      const [provList, campList] = await Promise.all([
        api.listProviders(),
        api.listCampaigns(),
      ]);
      setProviders(provList);
      setCampaigns(campList);
      if (campList.length > 0 && !activeCampaign) {
        const detail = await api.getCampaign(campList[0].id);
        setActiveCampaign(detail);
        setLiveEvents(detail.events);
      }
    } catch (err) {
      setErrorBanner(
        err instanceof Error ? err.message : "Unable to reach LeadForge backend."
      );
    }
  }, [activeCampaign]);

  useEffect(() => {
    refreshInitialData();
    return () => {
      unsubRef.current?.();
    };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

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
      setErrorBanner(err instanceof Error ? err.message : "Failed to launch campaign.");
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
    localStorage.setItem(STORAGE_KEY, JSON.stringify(keys));
    setErrorBanner("");
    refreshInitialData();
  };

  const hasCustomKeys = Boolean(
    apiKeys.google_places_api_key ||
      apiKeys.google_cse_api_key ||
      apiKeys.serpapi_key
  );

  // Show live preview queries while configuring, or executed queries from Cycle 1 when inspecting a run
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
        onOpenSettings={() => setSettingsOpen(true)}
      />

      <main className="mx-auto max-w-[1440px] px-4 py-6 sm:px-6">
        {errorBanner && (
          <div className="mb-4 rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-xs text-rose-200">
            {errorBanner}
          </div>
        )}

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          {/* Left Column: Builder + History */}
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

          {/* Right Column: Cycle Monitor + Query Sentences Inspector + Leads Workspace */}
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
    </div>
  );
}

export default App;
