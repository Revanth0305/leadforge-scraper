from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal
from pydantic import BaseModel, Field, model_validator


ProviderMode = Literal["demo", "serper", "google_places", "google_cse", "serpapi"]
EmailStatus = Literal["verified_mx", "no_mx", "unverified", "none"]
CampaignStatus = Literal["queued", "running", "completed", "failed"]
TurnoverTarget = Literal["enterprise_15cr", "wholesale", "all"]


class RuntimeApiKeys(BaseModel):
    google_places_api_key: str = ""
    google_cse_api_key: str = ""
    google_cse_cx: str = ""
    serpapi_key: str = ""
    serper_api_key: str = ""


class CampaignCreateRequest(BaseModel):
    name: str = Field(default="Untitled Lead Campaign", min_length=1, max_length=120)
    keywords: list[str] = Field(default_factory=list)
    locations: list[str] = Field(default_factory=list)
    modifiers: list[str] = Field(default_factory=list)
    provider: ProviderMode = "demo"
    max_leads: int = Field(default=50, ge=1, le=5000)
    enrich_websites: bool = True
    verify_mx: bool = True
    api_keys: RuntimeApiKeys | None = None

    # Phase 2: Trade & Geo Intelligence Mode
    trade_mode: bool = False
    state: str = ""
    verticals: list[str] = Field(default_factory=list)
    tiers: list[str] = Field(default_factory=lambda: ["tier1", "tier2", "tier3"])
    turnover_target: TurnoverTarget = "enterprise_15cr"
    include_brands: bool = True
    include_hubs: bool = True
    include_experience_centres: bool = True
    randomize_sentences: bool = True
    custom_proxies: list[str] = Field(default_factory=list)
    adaptive_followup: bool = True
    max_pages_per_query: int = Field(default=2, ge=1, le=3)

    @model_validator(mode="after")
    def validate_inputs(self) -> "CampaignCreateRequest":
        if not self.trade_mode and not [k for k in self.keywords if k.strip()]:
            raise ValueError("Provide at least one keyword or enable Trade Intelligence Mode.")
        if self.trade_mode and not self.state.strip():
            raise ValueError("State / Region is required in Trade Intelligence Mode.")
        return self


class RawDiscoveryLead(BaseModel):
    business_name: str
    category: str = ""
    website: str = ""
    domain: str = ""
    phones: list[str] = Field(default_factory=list)
    emails: list[str] = Field(default_factory=list)
    address: str = ""
    location_query: str = ""
    source_query: str = ""
    provider: str = ""
    rating: float | None = None
    review_count: int | None = None
    social_links: dict[str, str] = Field(default_factory=dict)
    summary: str = ""
    trade_hub: str = ""


class LeadRecord(BaseModel):
    id: str
    campaign_id: str
    business_name: str
    category: str = ""
    website: str = ""
    domain: str = ""
    emails: list[str] = Field(default_factory=list)
    primary_email: str = ""
    email_status: EmailStatus = "none"
    phones: list[str] = Field(default_factory=list)
    primary_phone: str = ""
    address: str = ""
    location_query: str = ""
    source_query: str = ""
    provider: str = ""
    rating: float | None = None
    review_count: int | None = None
    social_links: dict[str, str] = Field(default_factory=dict)
    summary: str = ""
    trade_hub: str = ""
    matched_brands: list[str] = Field(default_factory=list)
    matched_verticals: list[str] = Field(default_factory=list)
    scale_signal: str = ""
    score: int = 0
    created_at: str


class CycleEvent(BaseModel):
    campaign_id: str
    cycle: int = Field(ge=1, le=4)
    stage: Literal["matrix", "discovery", "enrichment", "validation", "complete", "error"]
    status: Literal["running", "done", "error"]
    message: str
    progress: int = Field(ge=0, le=100)
    stats: dict[str, Any] = Field(default_factory=dict)
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class UserPublic(BaseModel):
    id: str
    email: str
    name: str
    company: str = ""
    created_at: str


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=4, max_length=160)
    password: str = Field(..., min_length=6, max_length=128)
    name: str = Field(..., min_length=1, max_length=120)
    company: str = Field(default="", max_length=120)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=4, max_length=160)
    password: str = Field(..., min_length=1, max_length=128)


class AuthResponse(BaseModel):
    token: str
    user: UserPublic


class CampaignSummary(BaseModel):
    id: str
    user_id: str = ""
    name: str
    provider: ProviderMode
    status: CampaignStatus
    keywords: list[str]
    locations: list[str]
    modifiers: list[str]
    max_leads: int
    total_queries: int = 0
    total_leads: int = 0
    emails_found: int = 0
    mx_verified: int = 0
    error_message: str = ""
    created_at: str
    updated_at: str


class CampaignDetail(CampaignSummary):
    leads: list[LeadRecord] = Field(default_factory=list)
    events: list[CycleEvent] = Field(default_factory=list)


class ProviderInfo(BaseModel):
    id: ProviderMode
    name: str
    description: str
    configured: bool
    requires_keys: list[str]


class TradePlanRequest(BaseModel):
    state: str = Field(default="Karnataka", min_length=1)
    verticals: list[str] = Field(default_factory=lambda: ["tiles_sanitary"])
    tiers: list[str] = Field(default_factory=lambda: ["tier1", "tier2", "tier3"])
    turnover_target: TurnoverTarget = "enterprise_15cr"
    include_brands: bool = True
    include_hubs: bool = True
    include_experience_centres: bool = True
    randomize_sentences: bool = True
    custom_proxies: list[str] = Field(default_factory=list)
    max_queries: int = Field(default=80, ge=5, le=250)


class TradePlanResponse(BaseModel):
    state: str
    verticals: list[str]
    cities_by_tier: dict[str, list[str]]
    hubs: list[dict[str, str]]
    brands: list[str]
    scale_proxies: list[str]
    sample_queries: list[str]
    queries_detail: list[dict[str, str]] = Field(default_factory=list)
    total_queries: int
