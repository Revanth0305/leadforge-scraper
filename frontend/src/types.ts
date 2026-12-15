export type ProviderMode = "demo" | "google_places" | "google_cse" | "serpapi";
export type EmailStatus = "verified_mx" | "no_mx" | "unverified" | "none";
export type CampaignStatus = "queued" | "running" | "completed" | "failed";

export interface RuntimeApiKeys {
  google_places_api_key: string;
  google_cse_api_key: string;
  google_cse_cx: string;
  serpapi_key: string;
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
}
