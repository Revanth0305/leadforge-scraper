from __future__ import annotations

import httpx

from app.engine.matrix import ExpandedQuery
from app.models import RawDiscoveryLead
from app.providers.base import DiscoveryProvider, extract_domain, is_directory_domain


class GoogleCustomSearchProvider(DiscoveryProvider):
    """Official Google Custom Search JSON API provider (filters out directory aggregators)."""

    provider_id = "google_cse"
    endpoint = "https://www.googleapis.com/customsearch/v1"

    def __init__(self, api_key: str, cx: str) -> None:
        self.api_key = api_key.strip()
        self.cx = cx.strip()

    async def search(
        self,
        expanded_query: ExpandedQuery,
        limit: int = 10,
        max_pages: int = 1,
    ) -> list[RawDiscoveryLead]:
        if not self.api_key or not self.cx:
            raise ValueError("Google CSE API key and Search Engine ID (cx) are required.")

        params = {
            "key": self.api_key,
            "cx": self.cx,
            "q": expanded_query.query,
            "num": min(max(limit, 1), 10),
        }

        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(self.endpoint, params=params)
            if resp.status_code >= 400:
                raise RuntimeError(
                    f"Google CSE API error ({resp.status_code}): {resp.text[:300]}"
                )
            data = resp.json()

        leads: list[RawDiscoveryLead] = []
        for item in data.get("items", []):
            website = item.get("link") or ""
            domain = extract_domain(website)
            if not domain or is_directory_domain(domain):
                continue

            title = (item.get("title") or domain).split(" | ")[0].split(" - ")[0].strip()
            snippet = item.get("snippet") or ""

            leads.append(
                RawDiscoveryLead(
                    business_name=title[:120],
                    category=expanded_query.keyword.title(),
                    website=website,
                    domain=domain,
                    location_query=expanded_query.location,
                    source_query=expanded_query.query,
                    provider=self.provider_id,
                    summary=snippet[:300],
                )
            )
        return leads
