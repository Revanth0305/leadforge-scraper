from __future__ import annotations

import httpx

from app.engine.matrix import ExpandedQuery
from app.models import RawDiscoveryLead
from app.providers.base import DiscoveryProvider, extract_domain


class SerpApiProvider(DiscoveryProvider):
    """SerpAPI Google Maps provider for structured local & B2B lead discovery."""

    provider_id = "serpapi"
    endpoint = "https://serpapi.com/search.json"

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key.strip()

    async def search(
        self,
        expanded_query: ExpandedQuery,
        limit: int = 20,
        max_pages: int = 1,
    ) -> list[RawDiscoveryLead]:
        if not self.api_key:
            raise ValueError("SerpAPI key is required for serpapi provider.")

        params = {
            "engine": "google_maps",
            "q": expanded_query.query,
            "type": "search",
            "api_key": self.api_key,
        }

        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.get(self.endpoint, params=params)
            if resp.status_code >= 400:
                raise RuntimeError(f"SerpAPI error ({resp.status_code}): {resp.text[:300]}")
            data = resp.json()

        leads: list[RawDiscoveryLead] = []
        for item in data.get("local_results", [])[:limit]:
            website = item.get("website") or ""
            domain = extract_domain(website)
            phone = item.get("phone") or ""
            leads.append(
                RawDiscoveryLead(
                    business_name=item.get("title") or "Unknown Business",
                    category=item.get("type") or expanded_query.keyword.title(),
                    website=website,
                    domain=domain,
                    phones=[phone] if phone else [],
                    address=item.get("address") or "",
                    location_query=expanded_query.location,
                    source_query=expanded_query.query,
                    provider=self.provider_id,
                    rating=item.get("rating"),
                    review_count=item.get("reviews"),
                )
            )
        return leads
