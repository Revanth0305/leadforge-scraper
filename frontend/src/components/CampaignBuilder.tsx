import { useState } from "react";
import { Play, SlidersHorizontal, Sparkles } from "lucide-react";
import type { CampaignCreatePayload, ProviderInfo, ProviderMode, RuntimeApiKeys } from "../types";

interface CampaignBuilderProps {
  providers: ProviderInfo[];
  apiKeys: RuntimeApiKeys;
  isSubmitting: boolean;
  onLaunch: (payload: CampaignCreatePayload) => void;
  onOpenSettings: () => void;
}

const PRESETS = [
  {
    label: "Solar Installers",
    name: "Commercial Solar Outreach",
    keywords: "solar installer, commercial solar",
    locations: "Austin TX, Dallas TX",
    modifiers: "commercial, top rated",
  },
  {
    label: "Dental Clinics",
    name: "Dental Practices Q1",
    keywords: "dental clinic, cosmetic dentistry",
    locations: "Seattle WA, Bellevue WA",
    modifiers: "family, private",
  },
  {
    label: "B2B Logistics",
    name: "3PL & Freight Leads",
    keywords: "freight brokerage, 3pl warehouse",
    locations: "Chicago IL, Columbus OH",
    modifiers: "logistics",
  },
];

function splitList(raw: string): string[] {
  return raw
    .split(/[\n,]+/)
    .map((s) => s.trim())
    .filter(Boolean);
}

export function CampaignBuilder({
  providers,
  apiKeys,
  isSubmitting,
  onLaunch,
  onOpenSettings,
}: CampaignBuilderProps) {
  const [name, setName] = useState("Commercial Solar Outreach");
  const [keywordsRaw, setKeywordsRaw] = useState("solar installer, commercial solar");
  const [locationsRaw, setLocationsRaw] = useState("Austin TX, Dallas TX");
  const [modifiersRaw, setModifiersRaw] = useState("commercial");
  const [provider, setProvider] = useState<ProviderMode>("demo");
  const [maxLeads, setMaxLeads] = useState(20);
  const [enrichWebsites, setEnrichWebsites] = useState(true);
  const [verifyMx, setVerifyMx] = useState(true);

  const selectedProvider = providers.find((p) => p.id === provider);
  const hasRuntimeKeys =
    provider === "demo" ||
    (provider === "google_places" && Boolean(apiKeys.google_places_api_key || selectedProvider?.configured)) ||
    (provider === "google_cse" && Boolean((apiKeys.google_cse_api_key && apiKeys.google_cse_cx) || selectedProvider?.configured)) ||
    (provider === "serpapi" && Boolean(apiKeys.serpapi_key || selectedProvider?.configured));

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const keywords = splitList(keywordsRaw);
    if (keywords.length === 0) return;

    onLaunch({
      name: name.trim() || "Untitled Lead Campaign",
      keywords,
      locations: splitList(locationsRaw),
      modifiers: splitList(modifiersRaw),
      provider,
      max_leads: maxLeads,
      enrich_websites: enrichWebsites,
      verify_mx: verifyMx,
      api_keys: apiKeys,
    });
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 shadow-xl"
    >
      <div className="mb-4 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <SlidersHorizontal className="h-4 w-4 text-indigo-400" />
          <h2 className="text-sm font-semibold text-white">Campaign Builder</h2>
        </div>
        <span className="text-[11px] text-slate-400">Presets:</span>
      </div>

      <div className="mb-4 flex flex-wrap gap-1.5">
        {PRESETS.map((preset) => (
          <button
            key={preset.label}
            type="button"
            onClick={() => {
              setName(preset.name);
              setKeywordsRaw(preset.keywords);
              setLocationsRaw(preset.locations);
              setModifiersRaw(preset.modifiers);
            }}
            className="inline-flex items-center gap-1 rounded-md border border-slate-700/80 bg-slate-800/80 px-2.5 py-1 text-[11px] font-medium text-slate-300 transition hover:border-indigo-500/50 hover:text-white"
          >
            <Sparkles className="h-3 w-3 text-cyan-400" />
            {preset.label}
          </button>
        ))}
      </div>

      <div className="space-y-3.5">
        <div>
          <label className="mb-1 block text-xs font-medium text-slate-300">
            Campaign Name
          </label>
          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
            placeholder="e.g. Texas Dental Clinics"
          />
        </div>

        <div>
          <label className="mb-1 block text-xs font-medium text-slate-300">
            Seed Keywords <span className="text-slate-500">(comma or line separated)</span>
          </label>
          <textarea
            rows={2}
            value={keywordsRaw}
            onChange={(e) => setKeywordsRaw(e.target.value)}
            required
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
            placeholder="dental clinic, orthodontist"
          />
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-300">
              Locations
            </label>
            <input
              type="text"
              value={locationsRaw}
              onChange={(e) => setLocationsRaw(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
              placeholder="Austin TX, Dallas TX"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-300">
              Modifiers <span className="text-slate-500">(optional)</span>
            </label>
            <input
              type="text"
              value={modifiersRaw}
              onChange={(e) => setModifiersRaw(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
              placeholder="commercial, B2B"
            />
          </div>
        </div>

        <div>
          <div className="mb-1 flex items-center justify-between">
            <label className="text-xs font-medium text-slate-300">
              Google Discovery Provider
            </label>
            <span
              className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                hasRuntimeKeys
                  ? "bg-emerald-500/15 text-emerald-300"
                  : "bg-amber-500/15 text-amber-300"
              }`}
            >
              {hasRuntimeKeys ? "Ready" : "Key Needed"}
            </span>
          </div>
          <select
            value={provider}
            onChange={(e) => setProvider(e.target.value as ProviderMode)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-indigo-500 focus:outline-none"
          >
            {(providers.length
              ? providers
              : [
                  {
                    id: "demo" as ProviderMode,
                    name: "Showcase Demo Mode",
                    description: "",
                    configured: true,
                    requires_keys: [],
                  },
                ]
            ).map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
          {selectedProvider && (
            <p className="mt-1 text-[11px] text-slate-400">
              {selectedProvider.description}
            </p>
          )}
          {!hasRuntimeKeys && (
            <button
              type="button"
              onClick={onOpenSettings}
              className="mt-1.5 text-xs font-medium text-amber-300 underline hover:text-amber-200"
            >
              Add API key for {selectedProvider?.name}
            </button>
          )}
        </div>

        <div>
          <div className="mb-1 flex items-center justify-between text-xs">
            <span className="font-medium text-slate-300">Max Leads</span>
            <span className="font-semibold text-indigo-300">{maxLeads}</span>
          </div>
          <input
            type="range"
            min={5}
            max={100}
            step={5}
            value={maxLeads}
            onChange={(e) => setMaxLeads(Number(e.target.value))}
            className="w-full accent-indigo-500"
          />
        </div>

        <div className="grid grid-cols-2 gap-2 pt-1">
          <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-slate-800 bg-slate-950/60 px-3 py-2 text-xs text-slate-300">
            <input
              type="checkbox"
              checked={enrichWebsites}
              onChange={(e) => setEnrichWebsites(e.target.checked)}
              className="rounded accent-indigo-500"
            />
            Crawl Websites
          </label>
          <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-slate-800 bg-slate-950/60 px-3 py-2 text-xs text-slate-300">
            <input
              type="checkbox"
              checked={verifyMx}
              onChange={(e) => setVerifyMx(e.target.checked)}
              className="rounded accent-indigo-500"
            />
            Verify MX DNS
          </label>
        </div>

        <button
          type="submit"
          disabled={isSubmitting || !hasRuntimeKeys}
          className="flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-indigo-600 to-cyan-600 px-4 py-2.5 text-sm font-semibold text-white shadow-lg shadow-indigo-500/20 transition hover:from-indigo-500 hover:to-cyan-500 disabled:cursor-not-allowed disabled:opacity-50"
        >
          <Play className="h-4 w-4 fill-current" />
          {isSubmitting ? "Launching Pipeline..." : "Launch 4-Cycle Scrape"}
        </button>
      </div>
    </form>
  );
}
