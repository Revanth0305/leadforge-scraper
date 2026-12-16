import { useEffect, useState } from "react";
import { Building2, Compass, MapPin, Play, Shuffle, SlidersHorizontal, Sparkles } from "lucide-react";
import { api } from "../api";
import type {
  CampaignCreatePayload,
  ProviderInfo,
  ProviderMode,
  RuntimeApiKeys,
  TradeCatalog,
  TradePlanResponse,
  TurnoverTarget,
} from "../types";

interface CampaignBuilderProps {
  providers: ProviderInfo[];
  apiKeys: RuntimeApiKeys;
  isSubmitting: boolean;
  onLaunch: (payload: CampaignCreatePayload) => void;
  onOpenSettings: () => void;
  onPlanPreviewChange?: (plan: TradePlanResponse | null) => void;
}

const DEFAULT_VERTICALS = [
  { id: "tiles_sanitary", name: "Tiles & Sanitary" },
  { id: "marble_granite", name: "Marble & Granite" },
  { id: "hardware_fittings", name: "Hardware & Fittings" },
  { id: "wood_surface", name: "Wood & Surface" },
  { id: "lighting_electrical", name: "Lighting & Electrical" },
  { id: "appliances_electronics", name: "Appliances & Electronics" },
  { id: "glassware_crockery", name: "Glassware & Crockery" },
  { id: "home_decor", name: "Home Decor" },
  { id: "fabric", name: "Fabric" },
  { id: "garment", name: "Garment" },
  { id: "dress_material", name: "Dress Material" },
  { id: "food_fmcg", name: "Food & FMCG" },
  { id: "raw_material_processing", name: "Raw Material Processing" },
  { id: "heavy_equipment", name: "Heavy Equipment" },
];

const DEFAULT_STATES = [
  "Karnataka",
  "Maharashtra",
  "Tamil Nadu",
  "Telangana",
  "Gujarat",
  "Kerala",
  "Delhi NCR",
];

const LEAD_PRESETS = [50, 250, 1000, 2500, 5000];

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
  onPlanPreviewChange,
}: CampaignBuilderProps) {
  const [tradeMode, setTradeMode] = useState(true);
  const [name, setName] = useState("Karnataka SixOrbit Verticals");

  // Trade Intelligence state
  const [catalog, setCatalog] = useState<TradeCatalog | null>(null);
  const [stateName, setStateName] = useState("Karnataka");
  const [selectedVerticals, setSelectedVerticals] = useState<string[]>([
    "tiles_sanitary",
    "wood_surface",
  ]);
  const [selectedTiers, setSelectedTiers] = useState<string[]>([
    "tier1",
    "tier2",
    "tier3",
  ]);
  const [turnoverTarget, setTurnoverTarget] =
    useState<TurnoverTarget>("enterprise_15cr");
  const [customProxiesRaw, setCustomProxiesRaw] = useState("");
  const [includeBrands, setIncludeBrands] = useState(true);
  const [includeHubs, setIncludeHubs] = useState(true);
  const [includeExperienceCentres, setIncludeExperienceCentres] = useState(true);
  const [randomizeSentences, setRandomizeSentences] = useState(true);
  const [shuffleNonce, setShuffleNonce] = useState(0);
  const [planPreview, setPlanPreview] = useState<TradePlanResponse | null>(null);

  // Classic Keyword state
  const [keywordsRaw, setKeywordsRaw] = useState("solar installer, commercial solar");
  const [locationsRaw, setLocationsRaw] = useState("Austin TX, Dallas TX");
  const [modifiersRaw, setModifiersRaw] = useState("commercial");

  // Shared execution settings
  const [provider, setProvider] = useState<ProviderMode>("demo");
  const [maxLeads, setMaxLeads] = useState(100);
  const [enrichWebsites, setEnrichWebsites] = useState(true);
  const [verifyMx, setVerifyMx] = useState(true);
  const [adaptiveFollowup, setAdaptiveFollowup] = useState(true);

  useEffect(() => {
    api
      .getIntelligenceCatalog()
      .then(setCatalog)
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!tradeMode || !stateName.trim() || selectedVerticals.length === 0) {
      onPlanPreviewChange?.(null);
      return;
    }
    let cancelled = false;
    const queryBudget = Math.min(250, Math.max(36, Math.floor(maxLeads / 15) + 12));
    api
      .previewTradePlan({
        state: stateName,
        verticals: selectedVerticals,
        tiers: selectedTiers.length ? selectedTiers : ["tier1"],
        turnover_target: turnoverTarget,
        include_brands: includeBrands,
        include_hubs: includeHubs,
        include_experience_centres: includeExperienceCentres,
        randomize_sentences: randomizeSentences,
        custom_proxies: splitList(customProxiesRaw),
        max_queries: queryBudget,
      })
      .then((res) => {
        if (!cancelled) {
          setPlanPreview(res);
          onPlanPreviewChange?.(res);
        }
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [
    tradeMode,
    stateName,
    selectedVerticals,
    selectedTiers,
    turnoverTarget,
    includeBrands,
    includeHubs,
    includeExperienceCentres,
    randomizeSentences,
    shuffleNonce,
    customProxiesRaw,
    maxLeads,
  ]); // eslint-disable-line react-hooks/exhaustive-deps

  const toggleVertical = (vid: string) => {
    setSelectedVerticals((prev) =>
      prev.includes(vid)
        ? prev.length > 1
          ? prev.filter((v) => v !== vid)
          : prev
        : [...prev, vid]
    );
  };

  const toggleTier = (tier: string) => {
    setSelectedTiers((prev) =>
      prev.includes(tier)
        ? prev.length > 1
          ? prev.filter((t) => t !== tier)
          : prev
        : [...prev, tier]
    );
  };

  const selectedProvider = providers.find((p) => p.id === provider);
  const hasRuntimeKeys =
    provider === "demo" ||
    (provider === "serper" &&
      Boolean(apiKeys.serper_api_key || selectedProvider?.configured)) ||
    (provider === "google_places" &&
      Boolean(apiKeys.google_places_api_key || selectedProvider?.configured)) ||
    (provider === "google_cse" &&
      Boolean(
        (apiKeys.google_cse_api_key && apiKeys.google_cse_cx) ||
          selectedProvider?.configured
      )) ||
    (provider === "serpapi" &&
      Boolean(apiKeys.serpapi_key || selectedProvider?.configured));

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (tradeMode) {
      onLaunch({
        name: name.trim() || `${stateName} Trade Campaign`,
        keywords: [],
        locations: [],
        modifiers: [],
        provider,
        max_leads: maxLeads,
        enrich_websites: enrichWebsites,
        verify_mx: verifyMx,
        api_keys: apiKeys,
        trade_mode: true,
        state: stateName.trim(),
        verticals: selectedVerticals,
        tiers: selectedTiers,
        turnover_target: turnoverTarget,
        include_brands: includeBrands,
        include_hubs: includeHubs,
        include_experience_centres: includeExperienceCentres,
        randomize_sentences: randomizeSentences,
        custom_proxies: splitList(customProxiesRaw),
        adaptive_followup: adaptiveFollowup,
        max_pages_per_query: 2,
      });
      return;
    }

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
      trade_mode: false,
      include_experience_centres: includeExperienceCentres,
      randomize_sentences: randomizeSentences,
      adaptive_followup: adaptiveFollowup,
      max_pages_per_query: 2,
    });
  };

  const verticalsList = catalog?.verticals ?? DEFAULT_VERTICALS;
  const statesList = catalog?.states ?? DEFAULT_STATES;
  const totalCities = planPreview
    ? Object.values(planPreview.cities_by_tier).reduce((s, arr) => s + arr.length, 0)
    : 0;

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 shadow-xl"
    >
      <div className="mb-3 flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <SlidersHorizontal className="h-4 w-4 text-indigo-400" />
          <h2 className="text-sm font-semibold text-white">Campaign Builder</h2>
        </div>

        {/* Mode Switcher */}
        <div className="inline-flex rounded-lg border border-slate-700 bg-slate-950 p-0.5 text-[11px]">
          <button
            type="button"
            onClick={() => {
              setTradeMode(true);
              setName("Karnataka SixOrbit Verticals");
            }}
            className={`rounded-md px-2.5 py-1 font-medium transition ${
              tradeMode
                ? "bg-indigo-600 text-white"
                : "text-slate-400 hover:text-white"
            }`}
          >
            Trade Hub Mode
          </button>
          <button
            type="button"
            onClick={() => {
              setTradeMode(false);
              setName("Custom Keyword Outreach");
            }}
            className={`rounded-md px-2.5 py-1 font-medium transition ${
              !tradeMode
                ? "bg-indigo-600 text-white"
                : "text-slate-400 hover:text-white"
            }`}
          >
            Custom Keywords
          </button>
        </div>
      </div>

      <div className="space-y-3.5">
        <div>
          <div className="mb-1 flex items-center justify-between">
            <label className="text-xs font-medium text-slate-300">
              Run Label
            </label>
            <span className="text-[10px] text-slate-500">
              Saved history &amp; Excel filename only
            </span>
          </div>
          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
          />
        </div>

        {tradeMode ? (
          <>
            {/* Industry Verticals (All 14 SixOrbit Industries) */}
            <div>
              <div className="mb-1.5 flex items-center justify-between">
                <label className="flex items-center gap-1.5 text-xs font-medium text-slate-300">
                  <Building2 className="h-3.5 w-3.5 text-cyan-400" />
                  SixOrbit Verticals ({selectedVerticals.length}/14)
                </label>
                <span className="text-[10px] text-slate-500">Multi-select</span>
              </div>
              <div className="flex max-h-32 flex-wrap gap-1.5 overflow-y-auto rounded-xl border border-slate-800/80 bg-slate-950/50 p-2">
                {verticalsList.map((v) => {
                  const active = selectedVerticals.includes(v.id);
                  return (
                    <button
                      key={v.id}
                      type="button"
                      onClick={() => toggleVertical(v.id)}
                      className={`rounded-md border px-2 py-1 text-[11px] font-medium transition ${
                        active
                          ? "border-indigo-500 bg-indigo-500/20 text-indigo-200"
                          : "border-slate-800 bg-slate-900/90 text-slate-400 hover:text-slate-200"
                      }`}
                    >
                      {v.name}
                    </button>
                  );
                })}
              </div>
            </div>

            {/* State + City Tiers */}
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-300">
                  Target State / Region
                </label>
                <input
                  list="leadforge-states"
                  value={stateName}
                  onChange={(e) => setStateName(e.target.value)}
                  required
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-indigo-500 focus:outline-none"
                  placeholder="Any state or city"
                />
                <datalist id="leadforge-states">
                  {statesList.map((st) => (
                    <option key={st} value={st} />
                  ))}
                </datalist>
              </div>

              <div>
                <label className="mb-1 block text-xs font-medium text-slate-300">
                  Scale / Turnover Proxy
                </label>
                <select
                  value={turnoverTarget}
                  onChange={(e) =>
                    setTurnoverTarget(e.target.value as TurnoverTarget)
                  }
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-indigo-500 focus:outline-none"
                >
                  <option value="enterprise_15cr">₹15 Cr+ (Luxury & Flagship)</option>
                  <option value="wholesale">Wholesale & Distributors</option>
                  <option value="all">All Dealers & Showrooms</option>
                </select>
              </div>
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-slate-300">
                Add Custom Scale / Proxy Keywords{" "}
                <span className="text-slate-500">(optional)</span>
              </label>
              <input
                type="text"
                value={customProxiesRaw}
                onChange={(e) => setCustomProxiesRaw(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
                placeholder="e.g. Italian collection, B2B turnkey, mega gallery"
              />
            </div>

            {/* City Tiers */}
            <div>
              <span className="mb-1.5 block text-xs font-medium text-slate-300">
                City Tiers to Auto-Discover
              </span>
              <div className="grid grid-cols-3 gap-2">
                {[
                  { id: "tier1", label: "Tier 1" },
                  { id: "tier2", label: "Tier 2" },
                  { id: "tier3", label: "Tier 3" },
                ].map((tier) => {
                  const active = selectedTiers.includes(tier.id);
                  return (
                    <button
                      key={tier.id}
                      type="button"
                      onClick={() => toggleTier(tier.id)}
                      className={`rounded-lg border px-2 py-1.5 text-xs font-medium transition ${
                        active
                          ? "border-cyan-500/60 bg-cyan-500/15 text-cyan-200"
                          : "border-slate-800 bg-slate-950 text-slate-400"
                      }`}
                    >
                      {tier.label}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="grid grid-cols-2 gap-2">
              <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-slate-800 bg-slate-950/60 px-3 py-2 text-xs text-slate-300">
                <input
                  type="checkbox"
                  checked={includeHubs}
                  onChange={(e) => setIncludeHubs(e.target.checked)}
                  className="rounded accent-indigo-500"
                />
                Trade Hubs (e.g. Timber Yard)
              </label>
              <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-slate-800 bg-slate-950/60 px-3 py-2 text-xs text-slate-300">
                <input
                  type="checkbox"
                  checked={includeBrands}
                  onChange={(e) => setIncludeBrands(e.target.checked)}
                  className="rounded accent-indigo-500"
                />
                Brand Anchors
              </label>
              <label
                title="Uncheck to skip brand-owned Experience Centres & Flagships (target independent dealers only)"
                className="flex cursor-pointer items-center gap-2 rounded-lg border border-slate-800 bg-slate-950/60 px-3 py-2 text-xs text-slate-300"
              >
                <input
                  type="checkbox"
                  checked={includeExperienceCentres}
                  onChange={(e) => setIncludeExperienceCentres(e.target.checked)}
                  className="rounded accent-indigo-500"
                />
                Include Experience Centres
              </label>
              <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-slate-800 bg-slate-950/60 px-3 py-2 text-xs text-slate-300">
                <input
                  type="checkbox"
                  checked={randomizeSentences}
                  onChange={(e) => setRandomizeSentences(e.target.checked)}
                  className="rounded accent-indigo-500"
                />
                Fresh Random Sentences
              </label>
            </div>

            {/* Live Trade Intelligence Preview */}
            {planPreview && (
              <div className="rounded-xl border border-indigo-500/25 bg-slate-950/90 p-3 text-[11px]">
                <div className="mb-1.5 flex items-center justify-between font-semibold text-indigo-300">
                  <span className="flex items-center gap-1.5">
                    <Compass className="h-3.5 w-3.5" />
                    Auto-Mapped Intelligence (0 AI Tokens)
                  </span>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setShuffleNonce((n) => n + 1)}
                      title="Generate fresh random sentences"
                      className="inline-flex items-center gap-1 rounded border border-indigo-500/30 bg-indigo-500/10 px-1.5 py-0.5 text-[10px] font-medium text-indigo-200 hover:bg-indigo-500/20"
                    >
                      <Shuffle className="h-2.5 w-2.5" />
                      Shuffle
                    </button>
                    <span>{planPreview.total_queries} sentences</span>
                  </div>
                </div>
                <div className="space-y-1 text-slate-300">
                  <div className="flex items-start gap-1.5">
                    <MapPin className="mt-0.5 h-3 w-3 shrink-0 text-cyan-400" />
                    <span>
                      <strong>{totalCities} Cities:</strong>{" "}
                      {Object.values(planPreview.cities_by_tier)
                        .flat()
                        .slice(0, 6)
                        .join(", ")}
                      {totalCities > 6 ? ` +${totalCities - 6} more` : ""}
                    </span>
                  </div>
                  {planPreview.hubs.length > 0 && (
                    <div className="text-slate-400">
                      <strong className="text-emerald-300">
                        {planPreview.hubs.length} Famous Hubs:
                      </strong>{" "}
                      {planPreview.hubs
                        .slice(0, 3)
                        .map((h) => h.hub)
                        .join(" • ")}
                    </div>
                  )}
                  {planPreview.brands.length > 0 && (
                    <div className="text-slate-400">
                      <strong className="text-amber-300">Brands:</strong>{" "}
                      {planPreview.brands.slice(0, 5).join(", ")}
                      {planPreview.brands.length > 5
                        ? ` +${planPreview.brands.length - 5}`
                        : ""}
                    </div>
                  )}
                </div>
              </div>
            )}
          </>
        ) : (
          <>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-300">
                Seed Keywords{" "}
                <span className="text-slate-500">(comma or line separated)</span>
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
          </>
        )}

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

        {/* Max Unique Leads up to 5,000 */}
        <div>
          <div className="mb-1 flex items-center justify-between text-xs">
            <span className="font-medium text-slate-300">Max Unique Leads</span>
            <span className="font-semibold text-indigo-300">
              {maxLeads.toLocaleString()}
            </span>
          </div>
          <input
            type="range"
            min={25}
            max={5000}
            step={25}
            value={maxLeads}
            onChange={(e) => setMaxLeads(Number(e.target.value))}
            className="w-full accent-indigo-500"
          />
          <div className="mt-1.5 flex flex-wrap gap-1">
            {LEAD_PRESETS.map((preset) => (
              <button
                key={preset}
                type="button"
                onClick={() => setMaxLeads(preset)}
                className={`rounded border px-2 py-0.5 text-[10px] font-medium transition ${
                  maxLeads === preset
                    ? "border-indigo-500 bg-indigo-500/20 text-indigo-200"
                    : "border-slate-800 bg-slate-950 text-slate-400 hover:text-slate-200"
                }`}
              >
                {preset.toLocaleString()}
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-3 gap-2 pt-1">
          <label className="flex cursor-pointer items-center gap-1.5 rounded-lg border border-slate-800 bg-slate-950/60 px-2.5 py-2 text-[11px] text-slate-300">
            <input
              type="checkbox"
              checked={adaptiveFollowup}
              onChange={(e) => setAdaptiveFollowup(e.target.checked)}
              className="rounded accent-indigo-500"
            />
            Adaptive Wave 2
          </label>
          <label className="flex cursor-pointer items-center gap-1.5 rounded-lg border border-slate-800 bg-slate-950/60 px-2.5 py-2 text-[11px] text-slate-300">
            <input
              type="checkbox"
              checked={enrichWebsites}
              onChange={(e) => setEnrichWebsites(e.target.checked)}
              className="rounded accent-indigo-500"
            />
            Crawl Websites
          </label>
          <label className="flex cursor-pointer items-center gap-1.5 rounded-lg border border-slate-800 bg-slate-950/60 px-2.5 py-2 text-[11px] text-slate-300">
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
          <Sparkles className="h-4 w-4" />
          <Play className="h-3.5 w-3.5 fill-current" />
          {isSubmitting ? "Launching Pipeline..." : "Launch 4-Cycle Scrape"}
        </button>
      </div>
    </form>
  );
}
