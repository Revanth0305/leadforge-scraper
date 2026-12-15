from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal
from pydantic import BaseModel, Field


ProviderMode = Literal["demo", "google_places", "google_cse", "serpapi"]
EmailStatus = Literal["verified_mx", "no_mx", "unverified", "none"]
CampaignStatus = Literal["queued", "running", "completed", "failed"]


class RuntimeApiKeys(BaseModel):
    google_places_api_key: str = ""
    google_cse_api_key: str = ""
    google_cse_cx: str = ""
    serpapi_key: str = ""


class CampaignCreateRequest(BaseModel):
    name: str = Field(default="Untitled Lead Campaign", min_length=1, max_length=120)
    keywords: list[str] = Field(..., min_length=1)
    locations: list[str] = Field(default_factory=list)
    modifiers: list[str] = Field(default_factory=list)
    provider: ProviderMode = "demo"
    max_leads: int = Field(default=25, ge=1, le=200)
    enrich_websites: bool = True
    verify_mx: bool = True
    api_keys: RuntimeApiKeys | None = None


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


class CampaignSummary(BaseModel):
    id: str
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
