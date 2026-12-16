from __future__ import annotations

import httpx

from app.engine.matrix import ExpandedQuery
from app.models import RawDiscoveryLead
from app.providers.base import DiscoveryProvider, extract_domain


class SerperMapsProvider(DiscoveryProvider):
    """Serper.dev Google Maps provider (2,500 free queries on signup, fast JSON SERP)."""

    provider_id = "serper"
    endpoint = "https://google.serper.dev/maps"

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key.strip()

    async def search(
        self,
        expanded_query: ExpandedQuery,
        limit: int = 20,
        max_pages: int = 2,
    ) -> list[RawDiscoveryLead]:
        if not self.api_key:
            raise ValueError("Serper.dev API key is required for serper provider.")

        headers = {
            "X-API-KEY": self.api_key,
            "Content-Type": "application/json",
        }

        leads: list[RawDiscoveryLead] = []
        pages_to_fetch = min(max(max_pages, 1), 3)

        async with httpx.AsyncClient(timeout=20.0) as client:
            for page in range(1, pages_to_fetch + 1):
                payload: dict[str, object] = {
                    "q": expanded_query.query,
                    "gl": "in",
                    "hl": "en",
                    "page": page,
                }
                resp = await client.post(self.endpoint, headers=headers, json=payload)
                if resp.status_code >= 400:
                    raise RuntimeError(
                        f"Serper.dev API error ({resp.status_code}): {resp.text[:300]}"
                    )
                data = resp.json()
                places = data.get("places") or []
                if not places:
                    break

                for place in places:
                    website = place.get("website") or ""
                    domain = extract_domain(website)
                    phone = place.get("phoneNumber") or ""
                    leads.append(
                        RawDiscoveryLead(
                            business_name=place.get("title") or "Unknown Business",
                            category=place.get("type") or expanded_query.keyword,
                            website=website,
                            domain=domain,
                            phones=[phone] if phone else [],
                            address=place.get("address") or "",
                            location_query=expanded_query.location,
                            source_query=expanded_query.query,
                            provider=self.provider_id,
                            rating=place.get("rating"),
                            review_count=place.get("ratingCount"),
                            trade_hub=expanded_query.location,
                        )
                    )
                    if len(leads) >= limit:
                        return leads

        return leads
