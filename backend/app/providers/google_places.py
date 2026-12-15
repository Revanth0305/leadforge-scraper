from __future__ import annotations

import httpx

from app.engine.matrix import ExpandedQuery
from app.models import RawDiscoveryLead
from app.providers.base import DiscoveryProvider, extract_domain


class GooglePlacesProvider(DiscoveryProvider):
    """Official Google Places API (New) Text Search provider with nextPageToken pagination."""

    provider_id = "google_places"
    endpoint = "https://places.googleapis.com/v1/places:searchText"

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key.strip()

    async def search(
        self,
        expanded_query: ExpandedQuery,
        limit: int = 20,
        max_pages: int = 2,
    ) -> list[RawDiscoveryLead]:
        if not self.api_key:
            raise ValueError("Google Places API key is required for google_places provider.")

        headers = {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": self.api_key,
            "X-Goog-FieldMask": (
                "places.displayName,places.formattedAddress,places.websiteUri,"
                "places.nationalPhoneNumber,places.internationalPhoneNumber,"
                "places.primaryTypeDisplayName,places.rating,places.userRatingCount,"
                "nextPageToken"
            ),
        }

        leads: list[RawDiscoveryLead] = []
        page_token: str | None = None
        pages_to_fetch = min(max(max_pages, 1), 3)

        async with httpx.AsyncClient(timeout=20.0) as client:
            for _ in range(pages_to_fetch):
                payload: dict[str, object] = {
                    "textQuery": expanded_query.query,
                    "pageSize": min(max(limit, 1), 20),
                }
                if page_token:
                    payload["pageToken"] = page_token

                resp = await client.post(self.endpoint, headers=headers, json=payload)
                if resp.status_code >= 400:
                    raise RuntimeError(
                        f"Google Places API error ({resp.status_code}): {resp.text[:300]}"
                    )
                data = resp.json()

                for place in data.get("places", []):
                    name_obj = place.get("displayName") or {}
                    business_name = name_obj.get("text") or "Unknown Business"
                    website = place.get("websiteUri") or ""
                    domain = extract_domain(website)

                    phones: list[str] = []
                    for key in ("internationalPhoneNumber", "nationalPhoneNumber"):
                        val = place.get(key)
                        if val and val not in phones:
                            phones.append(val)

                    category = (place.get("primaryTypeDisplayName") or {}).get(
                        "text"
                    ) or expanded_query.keyword
                    leads.append(
                        RawDiscoveryLead(
                            business_name=business_name,
                            category=category,
                            website=website,
                            domain=domain,
                            phones=phones,
                            address=place.get("formattedAddress") or "",
                            location_query=expanded_query.location,
                            source_query=expanded_query.query,
                            provider=self.provider_id,
                            rating=place.get("rating"),
                            review_count=place.get("userRatingCount"),
                            trade_hub=expanded_query.location,
                        )
                    )
                    if len(leads) >= limit:
                        return leads

                page_token = data.get("nextPageToken")
                if not page_token:
                    break

        return leads
