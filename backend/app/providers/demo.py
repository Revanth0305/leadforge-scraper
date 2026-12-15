from __future__ import annotations

import asyncio
import hashlib
import random

from app.engine.matrix import ExpandedQuery
from app.models import RawDiscoveryLead
from app.providers.base import DiscoveryProvider


_BRAND_PREFIXES = [
    "Apex",
    "Summit",
    "Beacon",
    "Vanguard",
    "Horizon",
    "Northstar",
    "Crestview",
    "Bridgewater",
    "Pinnacle",
    "Sterling",
    "Atlas",
    "Evergreen",
    "Cobalt",
    "Oakridge",
    "Meridian",
    "Keystone",
]

_BRAND_SUFFIXES = [
    "Group",
    "Solutions",
    "Partners",
    "Associates",
    "Studio",
    "Works",
    "Co.",
    "Pro",
    "Labs",
    "Services",
]


class DemoDiscoveryProvider(DiscoveryProvider):
    """Generates domain-authentic sample leads for client showcases without requiring API keys."""

    provider_id = "demo"

    async def search(
        self,
        expanded_query: ExpandedQuery,
        limit: int = 20,
    ) -> list[RawDiscoveryLead]:
        await asyncio.sleep(0.25)

        seed = int(hashlib.sha256(expanded_query.query.encode("utf-8")).hexdigest()[:8], 16)
        rng = random.Random(seed)

        kw_title = expanded_query.keyword.strip().title()
        loc_label = expanded_query.location.strip() or "United States"
        loc_slug = "".join(ch for ch in loc_label.lower() if ch.isalnum())[:8]

        count = min(limit, rng.randint(5, 8))
        leads: list[RawDiscoveryLead] = []

        prefixes = rng.sample(_BRAND_PREFIXES, k=min(count, len(_BRAND_PREFIXES)))
        for idx, prefix in enumerate(prefixes):
            suffix = rng.choice(_BRAND_SUFFIXES)
            kw_word = kw_title.split()[0] if kw_title.split() else "Business"
            business_name = f"{prefix} {kw_word} {suffix}"

            domain_base = f"{prefix.lower()}{kw_word.lower()}{loc_slug if idx % 2 == 0 else ''}"
            domain_base = "".join(ch for ch in domain_base if ch.isalnum())
            domain = f"{domain_base}.com"
            website = f"https://{domain}"

            has_email = rng.random() > 0.15
            email_prefix = rng.choice(["hello", "sales", "contact", "info", "team"])
            emails = [f"{email_prefix}@{domain}"] if has_email else []

            area = rng.randint(210, 919)
            mid = rng.randint(200, 899)
            end = rng.randint(1000, 9999)
            phone = f"+1 ({area}) {mid}-{end}"

            rating = round(rng.uniform(4.1, 5.0), 1)
            reviews = rng.randint(14, 340)

            leads.append(
                RawDiscoveryLead(
                    business_name=business_name,
                    category=kw_title,
                    website=website,
                    domain=domain,
                    phones=[phone],
                    emails=emails,
                    address=f"{rng.randint(100, 4800)} Market St, {loc_label}",
                    location_query=expanded_query.location,
                    source_query=expanded_query.query,
                    provider="demo",
                    rating=rating,
                    review_count=reviews,
                    social_links={
                        "linkedin": f"https://linkedin.com/company/{domain_base}",
                    },
                    summary=(
                        f"[Demo Lead] {business_name} provides {expanded_query.keyword} "
                        f"services in {loc_label}."
                    ),
                )
            )

        return leads
