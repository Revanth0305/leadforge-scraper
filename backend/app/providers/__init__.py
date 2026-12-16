from __future__ import annotations

from app.config import settings
from app.models import ProviderInfo, ProviderMode, RuntimeApiKeys
from app.providers.base import DiscoveryProvider
from app.providers.demo import DemoDiscoveryProvider
from app.providers.google_cse import GoogleCustomSearchProvider
from app.providers.google_places import GooglePlacesProvider
from app.providers.serpapi import SerpApiProvider
from app.providers.serper import SerperMapsProvider


def resolve_provider(
    mode: ProviderMode,
    runtime_keys: RuntimeApiKeys | None = None,
) -> DiscoveryProvider:
    keys = runtime_keys or RuntimeApiKeys()
    if mode == "demo":
        return DemoDiscoveryProvider()
    if mode == "serper":
        api_key = keys.serper_api_key or settings.serper_api_key
        return SerperMapsProvider(api_key=api_key)
    if mode == "google_places":
        api_key = keys.google_places_api_key or settings.google_places_api_key
        return GooglePlacesProvider(api_key=api_key)
    if mode == "google_cse":
        api_key = keys.google_cse_api_key or settings.google_cse_api_key
        cx = keys.google_cse_cx or settings.google_cse_cx
        return GoogleCustomSearchProvider(api_key=api_key, cx=cx)
    if mode == "serpapi":
        api_key = keys.serpapi_key or settings.serpapi_key
        return SerpApiProvider(api_key=api_key)
    raise ValueError(f"Unsupported provider mode: {mode}")


def list_provider_info(runtime_keys: RuntimeApiKeys | None = None) -> list[ProviderInfo]:
    keys = runtime_keys or RuntimeApiKeys()
    return [
        ProviderInfo(
            id="demo",
            name="Showcase Demo Mode",
            description="Instant domain-realistic lead generation with live 4-cycle streaming (no API key required).",
            configured=True,
            requires_keys=[],
        ),
        ProviderInfo(
            id="serper",
            name="Serper.dev Google Maps (2,500 Free)",
            description="Fast Google Maps SERP API with 2,500 free queries on signup (no credit card required).",
            configured=bool(keys.serper_api_key or settings.serper_api_key),
            requires_keys=["serper_api_key"],
        ),
        ProviderInfo(
            id="google_places",
            name="Google Places API (New)",
            description="Official Google Maps business search returning verified names, addresses, phones, websites, and ratings.",
            configured=bool(keys.google_places_api_key or settings.google_places_api_key),
            requires_keys=["google_places_api_key"],
        ),
        ProviderInfo(
            id="google_cse",
            name="Google Custom Search API (Sunsetting 2027)",
            description="Legacy Google Web Search API (closing Jan 1, 2027; prefer Serper.dev or Google Places).",
            configured=bool(
                (keys.google_cse_api_key or settings.google_cse_api_key)
                and (keys.google_cse_cx or settings.google_cse_cx)
            ),
            requires_keys=["google_cse_api_key", "google_cse_cx"],
        ),
        ProviderInfo(
            id="serpapi",
            name="SerpAPI Google Maps (250 Free/mo)",
            description="Structured Google Maps SERP extraction via SerpAPI.",
            configured=bool(keys.serpapi_key or settings.serpapi_key),
            requires_keys=["serpapi_key"],
        ),
    ]
