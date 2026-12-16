export type ProviderMode = "demo" | "serper" | "google_places" | "google_cse" | "serpapi";
export type EmailStatus = "verified_mx" | "no_mx" | "unverified" | "none";
export type CampaignStatus = "queued" | "running" | "completed" | "failed";
export type TurnoverTarget = "enterprise_15cr" | "wholesale" | "all";

export interface UserPublic {
  id: string;
  email: string;
  name: string;
  company: string;
  created_at: string;
}

export interface AuthResponse {
  token: string;
  user: UserPublic;
}

export interface RuntimeApiKeys {
  google_places_api_key: string;
  google_cse_api_key: string;
  google_cse_cx: string;
  serpapi_key: string;
  serper_api_key: string;
}

export interface ProviderInfo {
  id: ProviderMode;
  name: string;
  description: string;
  configured: boolean;
  requires_keys: string[];
}

export interface LeadRecord {
  id: string;
  campaign_id: string;
  business_name: string;
  category: string;
  website: string;
  domain: string;
  emails: string[];
  primary_email: string;
  email_status: EmailStatus;
  phones: string[];
  primary_phone: string;
  address: string;
  location_query: string;
  source_query: string;
  provider: string;
  rating: number | null;
  review_count: number | null;
  social_links: Record<string, string>;
  summary: string;
  trade_hub: string;
  matched_brands: string[];
  matched_verticals: string[];
  scale_signal: string;
  score: number;
  created_at: string;
}

export interface CycleEvent {
  campaign_id: string;
  cycle: number;
  stage: "matrix" | "discovery" | "enrichment" | "validation" | "complete" | "error";
  status: "running" | "done" | "error";
  message: string;
  progress: number;
  stats: Record<string, unknown>;
  timestamp: string;
}

export interface CampaignSummary {
  id: string;
  name: string;
  provider: ProviderMode;
  status: CampaignStatus;
  keywords: string[];
  locations: string[];
  modifiers: string[];
  max_leads: number;
  total_queries: number;
  total_leads: number;
  emails_found: number;
  mx_verified: number;
  error_message: string;
  created_at: string;
  updated_at: string;
}

export interface CampaignDetail extends CampaignSummary {
  leads: LeadRecord[];
  events: CycleEvent[];
}

export interface CampaignCreatePayload {
  name: string;
  keywords: string[];
  locations: string[];
  modifiers: string[];
  provider: ProviderMode;
  max_leads: number;
  enrich_websites: boolean;
  verify_mx: boolean;
  api_keys?: RuntimeApiKeys;
  trade_mode?: boolean;
  state?: string;
  verticals?: string[];
  tiers?: string[];
  turnover_target?: TurnoverTarget;
  include_brands?: boolean;
  include_hubs?: boolean;
  include_experience_centres?: boolean;
  randomize_sentences?: boolean;
  custom_proxies?: string[];
  adaptive_followup?: boolean;
  max_pages_per_query?: number;
}

export interface QueryDetailItem {
  keyword: string;
  location: string;
  modifier: string;
  query: string;
}

export interface TradeVerticalInfo {
  id: string;
  name: string;
  brands: string[];
}

export interface TradeCatalog {
  states: string[];
  verticals: TradeVerticalInfo[];
}

export interface TradePlanResponse {
  state: string;
  verticals: string[];
  cities_by_tier: Record<string, string[]>;
  hubs: Array<{ hub: string; city: string; note: string; vertical: string }>;
  brands: string[];
  scale_proxies: string[];
  sample_queries: string[];
  queries_detail: QueryDetailItem[];
  total_queries: number;
}
