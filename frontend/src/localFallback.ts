import type {
  CampaignCreatePayload,
  CampaignDetail,
  CampaignSummary,
  CycleEvent,
  LeadRecord,
  ProviderInfo,
  QueryDetailItem,
  TradeCatalog,
  TradePlanResponse,
  TurnoverTarget,
} from "./types";

const STATIC_CATALOG: TradeCatalog = {
  states: [
    "Karnataka",
    "Maharashtra",
    "Tamil Nadu",
    "Telangana",
    "Gujarat",
    "Kerala",
    "Delhi NCR",
  ],
  verticals: [
    { id: "tiles_sanitary", name: "Tiles & Sanitary", brands: ["Kohler", "Jaquar", "Kajaria", "Somany", "Toto", "Grohe", "Roca", "Simpolo"] },
    { id: "marble_granite", name: "Marble & Granite", brands: ["Classic Marble Company", "Nitco", "Q-Stone", "KalingaStone", "R.K. Marble"] },
    { id: "hardware_fittings", name: "Hardware & Fittings", brands: ["Hettich", "Hafele", "Ebco", "Dormakaba", "Yale", "Ozone"] },
    { id: "wood_surface", name: "Wood & Surface", brands: ["CenturyPly", "Greenply", "Greenlam", "Merino", "Royale Touche"] },
    { id: "lighting_electrical", name: "Lighting & Electrical", brands: ["Philips Architectural", "Lutron", "Schneider Electric", "Havells Crabtree", "Jaquar Lighting"] },
    { id: "appliances_electronics", name: "Appliances & Electronics", brands: ["Bosch", "Siemens", "Miele", "Faber", "Elica", "Samsung"] },
    { id: "glassware_crockery", name: "Glassware & Crockery", brands: ["Noritake", "Borosil", "La Opala", "Corelle", "Villeroy & Boch"] },
    { id: "home_decor", name: "Home Decor", brands: ["D'Decor", "Nilkamal", "Asian Paints Nilaya", "Marshalls", "Stanley"] },
    { id: "fabric", name: "Fabric", brands: ["Raymond", "Arvind", "Siyaram", "Donear", "Vardhman"] },
    { id: "garment", name: "Garment", brands: ["Manyavar", "Louis Philippe", "Van Heusen", "Allen Solly", "Fabindia"] },
    { id: "dress_material", name: "Dress Material", brands: ["Nalli", "Kalanjali", "Pothys", "Kalyan Silks", "Soch"] },
    { id: "food_fmcg", name: "Food & FMCG", brands: ["ITC", "Hindustan Unilever", "Nestle", "Britannia", "Amul"] },
    { id: "raw_material_processing", name: "Raw Material Processing", brands: ["Tata Steel", "JSW Steel", "Hindalco", "Ultratech"] },
    { id: "heavy_equipment", name: "Heavy Equipment", brands: ["JCB", "Caterpillar", "Komatsu", "Tata Hitachi", "Volvo CE"] },
  ],
};

const STATE_CITIES: Record<string, Record<string, string[]>> = {
  karnataka: {
    tier1: ["Bengaluru"],
    tier2: ["Mysuru", "Mangaluru", "Hubballi-Dharwad", "Belagavi", "Kalaburagi"],
    tier3: ["Tumakuru", "Shivamogga", "Davanagere", "Ballari", "Udupi", "Hassan", "Vijayapura", "Mandya", "Hosapete", "Chikkamagaluru"],
  },
  maharashtra: {
    tier1: ["Mumbai", "Pune"],
    tier2: ["Nagpur", "Nashik", "Thane", "Kolhapur"],
    tier3: ["Solapur", "Sangli", "Satara", "Amravati"],
  },
  "tamil nadu": {
    tier1: ["Chennai"],
    tier2: ["Coimbatore", "Madurai", "Tiruchirappalli", "Salem"],
    tier3: ["Erode", "Tiruppur", "Vellore", "Hosur"],
  },
  telangana: {
    tier1: ["Hyderabad"],
    tier2: ["Warangal", "Nizamabad"],
    tier3: ["Karimnagar", "Khammam"],
  },
  gujarat: {
    tier1: ["Ahmedabad"],
    tier2: ["Surat", "Vadodara", "Rajkot"],
    tier3: ["Morbi", "Bhavnagar", "Jamnagar"],
  },
  kerala: {
    tier1: [],
    tier2: ["Kochi", "Thiruvananthapuram", "Kozhikode", "Thrissur"],
    tier3: ["Kollam", "Kannur", "Kottayam"],
  },
  "delhi ncr": {
    tier1: ["New Delhi", "Gurugram", "Noida"],
    tier2: ["Faridabad", "Ghaziabad"],
    tier3: ["Greater Noida", "Sonipat"],
  },
};

const KARNATAKA_HUBS: Record<string, Array<{ hub: string; city: string; note: string }>> = {
  tiles_sanitary: [
    { hub: "Banaswadi & Horamavu", city: "Bengaluru", note: "Large flagship tile & bath showrooms" },
    { hub: "Indiranagar 100 Feet Road", city: "Bengaluru", note: "Luxury sanitaryware experience centres" },
    { hub: "Jayanagar & JP Nagar", city: "Bengaluru", note: "High-ticket multi-brand tile galleries" },
    { hub: "Bommasandra & Hosur Road", city: "Bengaluru", note: "Large format slab & wholesale depots" },
    { hub: "Kuvempunagar", city: "Mysuru", note: "Retail & project sanitary showrooms" },
    { hub: "Kankanady & Falnir", city: "Mangaluru", note: "Coastal luxury tile showrooms" },
  ],
  wood_surface: [
    { hub: "Timber Yard Mysore Road", city: "Bengaluru", note: "Primary plywood, timber & veneer hub" },
    { hub: "Yeshwanthpur Timber Market", city: "Bengaluru", note: "Wholesale laminate & ply depots" },
    { hub: "Hennur & Banaswadi", city: "Bengaluru", note: "Architectural veneer & interior studios" },
    { hub: "Bannimantap", city: "Mysuru", note: "Regional timber & plywood cluster" },
  ],
  hardware_fittings: [
    { hub: "SP Road & Nagarthpet", city: "Bengaluru", note: "Historic wholesale hardware market" },
    { hub: "Jayanagar & Koramangala", city: "Bengaluru", note: "Architectural Hettich/Hafele studios" },
  ],
  lighting_electrical: [
    { hub: "BVK Iyengar Road & Chickpet", city: "Bengaluru", note: "Major electrical & lighting trade market" },
    { hub: "Indiranagar & Lavelle Road", city: "Bengaluru", note: "Luxury architectural lighting studios" },
  ],
  marble_granite: [
    { hub: "Jigani Industrial Area", city: "Bengaluru", note: "Flagship granite & Italian marble hub" },
    { hub: "Bannerghatta Road", city: "Bengaluru", note: "Imported marble & quartz galleries" },
  ],
};

const GLOBAL_15CR_PROXIES = [
  "luxury showroom",
  "experience centre",
  "flagship studio",
  "exclusive gallery",
  "multi-brand showroom",
  "authorized distributor",
  "super stockist",
  "C&F agent",
  "project supplier",
  "turnkey dealer",
  "display studio",
  "main dealer",
];

const LOCAL_STORAGE_CAMPAIGNS = "leadforge_static_campaigns_v1";

function loadCampaignsMap(): Record<string, CampaignDetail> {
  try {
    const raw = localStorage.getItem(LOCAL_STORAGE_CAMPAIGNS);
    return raw ? (JSON.parse(raw) as Record<string, CampaignDetail>) : {};
  } catch {
    return {};
  }
}

function saveCampaignsMap(map: Record<string, CampaignDetail>): void {
  try {
    localStorage.setItem(LOCAL_STORAGE_CAMPAIGNS, JSON.stringify(map));
  } catch {
    // Ignore quota errors
  }
}

export const staticFallback = {
  listProviders(): ProviderInfo[] {
    return [
      {
        id: "demo",
        name: "Showcase Demo Mode (Static UI)",
        description: "Interactive browser-side simulation with all 14 SixOrbit verticals, trade hubs, and CSV export.",
        configured: true,
        requires_keys: [],
      },
      {
        id: "serper",
        name: "Serper.dev Google Maps (2,500 Free)",
        description: "Requires Backend API URL + Serper.dev API key (2,500 free queries).",
        configured: false,
        requires_keys: ["serper_api_key"],
      },
      {
        id: "google_places",
        name: "Google Places API (New)",
        description: "Requires Backend API URL in Settings + Google Places API key.",
        configured: false,
        requires_keys: ["google_places_api_key"],
      },
      {
        id: "google_cse",
        name: "Google Custom Search API",
        description: "Requires Backend API URL in Settings + CSE key.",
        configured: false,
        requires_keys: ["google_cse_api_key", "google_cse_cx"],
      },
      {
        id: "serpapi",
        name: "SerpAPI Google Maps",
        description: "Requires Backend API URL in Settings + SerpAPI key.",
        configured: false,
        requires_keys: ["serpapi_key"],
      },
    ];
  },

  getCatalog(): TradeCatalog {
    return STATIC_CATALOG;
  },

  previewTradePlan(payload: {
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
  }): TradePlanResponse {
    const key = payload.state.trim().toLowerCase();
    const rawCities = STATE_CITIES[key] || { tier1: [payload.state.trim()] };
    const citiesByTier: Record<string, string[]> = {};
    for (const tier of ["tier1", "tier2", "tier3"]) {
      if (payload.tiers.includes(tier) && rawCities[tier]) {
        citiesByTier[tier] = rawCities[tier];
      }
    }
    const allCities = Object.values(citiesByTier).flat();
    const selectedVerts = STATIC_CATALOG.verticals.filter((v) =>
      payload.verticals.includes(v.id)
    );
    const verts = selectedVerts.length ? selectedVerts : [STATIC_CATALOG.verticals[0]];

    const hubs: TradePlanResponse["hubs"] = [];
    if (payload.include_hubs && key === "karnataka") {
      for (const v of verts) {
        for (const h of KARNATAKA_HUBS[v.id] || []) {
          if (allCities.includes(h.city)) {
            hubs.push({ ...h, vertical: v.id });
          }
        }
      }
    }

    const brands = payload.include_brands
      ? Array.from(new Set(verts.flatMap((v) => v.brands)))
      : [];
    const rawProxies = Array.from(
      new Set([...(payload.custom_proxies || []), ...GLOBAL_15CR_PROXIES])
    );
    const scaleProxies =
      payload.include_experience_centres === false
        ? rawProxies.filter(
            (p) => !p.includes("experience") && !p.includes("flagship") && !p.includes("exclusive gallery")
          )
        : rawProxies;

    const queries: QueryDetailItem[] = [];
    const maxQ = payload.max_queries ?? 36;
    for (const h of hubs) {
      if (queries.length >= maxQ) break;
      const v = verts[0];
      const proxy = scaleProxies[queries.length % scaleProxies.length];
      queries.push({
        keyword: v.name,
        location: `${h.hub} ${h.city}`,
        modifier: proxy,
        query: `${v.name.toLowerCase()} ${proxy} in ${h.hub} ${h.city}`,
      });
    }
    for (const city of allCities) {
      for (const v of verts) {
        if (queries.length >= maxQ) break;
        const proxy = scaleProxies[queries.length % scaleProxies.length];
        queries.push({
          keyword: v.name,
          location: city,
          modifier: proxy,
          query: `top ${v.name.toLowerCase()} ${proxy} in ${city} ${payload.state}`,
        });
        if (brands.length > 0 && queries.length < maxQ) {
          const brand = brands[queries.length % brands.length];
          queries.push({
            keyword: v.name,
            location: city,
            modifier: brand,
            query: `${brand} authorized showroom in ${city} ${payload.state}`,
          });
        }
      }
    }

    return {
      state: payload.state,
      verticals: verts.map((v) => v.id),
      cities_by_tier: citiesByTier,
      hubs,
      brands,
      scale_proxies: scaleProxies,
      sample_queries: queries.slice(0, 5).map((q) => q.query),
      queries_detail: queries,
      total_queries: queries.length,
    };
  },

  listCampaigns(): CampaignSummary[] {
    return Object.values(loadCampaignsMap())
      .sort((a, b) => b.created_at.localeCompare(a.created_at))
      .map(({ leads: _l, events: _e, ...summary }) => summary);
  },

  getCampaign(id: string): CampaignDetail | null {
    return loadCampaignsMap()[id] || null;
  },

  deleteCampaign(id: string): void {
    const map = loadCampaignsMap();
    delete map[id];
    saveCampaignsMap(map);
  },

  createAndRunCampaign(payload: CampaignCreatePayload): {
    summary: CampaignSummary;
    events: CycleEvent[];
  } {
    const id = Math.random().toString(36).slice(2, 11);
    const now = new Date().toISOString();
    const state = payload.state || "Karnataka";
    const plan = payload.trade_mode
      ? staticFallback.previewTradePlan({
          state,
          verticals: payload.verticals || ["tiles_sanitary"],
          tiers: payload.tiers || ["tier1", "tier2", "tier3"],
          turnover_target: payload.turnover_target || "enterprise_15cr",
          include_brands: payload.include_brands ?? true,
          include_hubs: payload.include_hubs ?? true,
          custom_proxies: payload.custom_proxies,
          max_queries: 36,
        })
      : null;

    const queries: QueryDetailItem[] = plan
      ? plan.queries_detail
      : (payload.keywords.length ? payload.keywords : ["showroom"]).map((kw) => ({
          keyword: kw,
          location: payload.locations[0] || "India",
          modifier: payload.modifiers[0] || "luxury showroom",
          query: `${kw} ${payload.modifiers[0] || "showroom"} ${payload.locations[0] || ""}`.trim(),
        }));

    const adaptiveQueries: QueryDetailItem[] =
      payload.adaptive_followup !== false
        ? (plan?.brands.slice(0, 3) || ["Kohler", "Jaquar"]).map((b) => ({
            keyword: STATIC_CATALOG.verticals.find((v) =>
              (payload.verticals || []).includes(v.id)
            )?.name || "Trade",
            location: state,
            modifier: `Adaptive Brand: ${b}`,
            query: `${b} exclusive experience centre and dealer ${state}`,
          }))
        : [];

    const prefixes = ["Nandi", "Cauvery", "Apex", "Deccan", "Vanguard", "Sterling", "Summit", "Meridian", "Crestview", "Oakridge"];
    const suffixes = ["Luxury Galleria", "Experience Centre", "Flagship Studio", "Buildmart", "Distributors", "Associates"];
    const count = Math.min(payload.max_leads, 24);
    const leads: LeadRecord[] = Array.from({ length: count }, (_, i) => {
      const q = queries[i % Math.max(queries.length, 1)];
      const prefix = prefixes[i % prefixes.length];
      const suffix = suffixes[i % suffixes.length];
      const name = `${prefix} ${q.keyword.split(" ")[0]} ${suffix}`;
      const domainBase = name.toLowerCase().replace(/[^a-z0-9]/g, "").slice(0, 18);
      const domain = `${domainBase}.com`;
      const hasEmail = i % 6 !== 5;
      const email = hasEmail ? `sales@${domain}` : "";
      const brand = plan?.brands[i % Math.max(plan.brands.length, 1)];
      return {
        id: `${id}_${i}`,
        campaign_id: id,
        business_name: name,
        category: q.keyword,
        website: `https://${domain}`,
        domain,
        emails: email ? [email] : [],
        primary_email: email,
        email_status: hasEmail ? "verified_mx" : "none",
        phones: [`+91 80 ${2200 + i * 17} ${4100 + i * 23}`],
        primary_phone: `+91 80 ${2200 + i * 17} ${4100 + i * 23}`,
        address: `#${18 + i * 9}, ${q.location}`,
        location_query: q.location,
        source_query: q.query,
        provider: "demo",
        rating: Number((4.2 + (i % 8) * 0.1).toFixed(1)),
        review_count: 45 + i * 19,
        social_links: { linkedin: `https://linkedin.com/company/${domainBase}` },
        summary: `[Static Demo] ${name} in ${q.location}.`,
        trade_hub: q.location,
        matched_brands: brand ? [brand] : [],
        matched_verticals: [q.keyword],
        scale_signal: "₹15 Cr+ Proxy (Flagship/High-Volume)",
        score: hasEmail ? 100 : 45,
        created_at: now,
      };
    });

    const emailsFound = leads.filter((l) => Boolean(l.primary_email)).length;
    const events: CycleEvent[] = [
      {
        campaign_id: id,
        cycle: 1,
        stage: "matrix",
        status: "done",
        message: `Generated ${queries.length} Wave 1 sentences (Static Netlify Preview).`,
        progress: 20,
        stats: {
          queries,
          cities_by_tier: plan?.cities_by_tier || {},
          hubs_count: plan?.hubs.length || 0,
        },
        timestamp: now,
      },
      {
        campaign_id: id,
        cycle: 2,
        stage: "discovery",
        status: "done",
        message: `Wave 1 + Adaptive Wave 2 (${adaptiveQueries.length} follow-ups) synchronized ${leads.length} unique leads.`,
        progress: 55,
        stats: { adaptive_queries: adaptiveQueries },
        timestamp: now,
      },
      {
        campaign_id: id,
        cycle: 3,
        stage: "enrichment",
        status: "done",
        message: `Enriched ${emailsFound}/${leads.length} business profiles.`,
        progress: 82,
        stats: {},
        timestamp: now,
      },
      {
        campaign_id: id,
        cycle: 4,
        stage: "complete",
        status: "done",
        message: `Static demo completed: ${leads.length} leads (${emailsFound} MX-verified). Connect a backend URL in API Keys for live Google data.`,
        progress: 100,
        stats: { total_leads: leads.length },
        timestamp: now,
      },
    ];

    const detail: CampaignDetail = {
      id,
      name: payload.name,
      provider: "demo",
      status: "completed",
      keywords: payload.keywords.length ? payload.keywords : payload.verticals || [],
      locations: payload.locations.length ? payload.locations : [state],
      modifiers: payload.modifiers,
      max_leads: payload.max_leads,
      total_queries: queries.length + adaptiveQueries.length,
      total_leads: leads.length,
      emails_found: emailsFound,
      mx_verified: emailsFound,
      error_message: "",
      created_at: now,
      updated_at: now,
      leads,
      events,
    };

    const map = loadCampaignsMap();
    map[id] = detail;
    saveCampaignsMap(map);

    const { leads: _l, events: _e, ...summary } = detail;
    return { summary, events };
  },

  downloadExport(id: string, format: "csv" | "json"): void {
    const detail = loadCampaignsMap()[id];
    if (!detail) return;
    const slug = detail.name.toLowerCase().replace(/[^a-z0-9]+/g, "_") || id;
    let content = "";
    let mime = "application/json";
    if (format === "json") {
      content = JSON.stringify(detail.leads, null, 2);
    } else {
      mime = "text/csv;charset=utf-8;";
      const headers = [
        "Business Name",
        "Category",
        "Score",
        "Scale Signal",
        "Trade Hub",
        "Matched Brands",
        "Primary Email",
        "Email Status",
        "Primary Phone",
        "Website",
        "Address",
        "Source Query",
      ];
      const rows = detail.leads.map((l) => [
        l.business_name,
        l.category,
        String(l.score),
        l.scale_signal,
        l.trade_hub,
        l.matched_brands.join("; "),
        l.primary_email,
        l.email_status,
        l.primary_phone,
        l.website,
        l.address,
        l.source_query,
      ]);
      content = [headers, ...rows]
        .map((r) => r.map((v) => `"${String(v).replace(/"/g, '""')}"`).join(","))
        .join("\n");
    }
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${slug}_leads.${format}`;
    a.click();
    URL.revokeObjectURL(url);
  },
};
