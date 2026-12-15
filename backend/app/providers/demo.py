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
    "Nandi",
    "Cauvery",
    "Deccan",
    "Vijaya",
]

_BRAND_SUFFIXES = [
    "Luxury Galleria",
    "Experience Centre",
    "Flagship Studio",
    "Enterprises",
    "Associates",
    "Trading Co.",
    "Buildmart",
    "Distributors",
    "Showroom",
    "Solutions",
]


class DemoDiscoveryProvider(DiscoveryProvider):
    """Generates domain-authentic sample leads for client showcases without requiring API keys."""

    provider_id = "demo"

    async def search(
        self,
        expanded_query: ExpandedQuery,
        limit: int = 20,
        max_pages: int = 1,
    ) -> list[RawDiscoveryLead]:
        await asyncio.sleep(0.15)

        seed = int(hashlib.sha256(expanded_query.query.encode("utf-8")).hexdigest()[:8], 16)
        rng = random.Random(seed)

        kw_title = expanded_query.keyword.strip().title()
        loc_label = expanded_query.location.strip() or "Karnataka"
        loc_slug = "".join(ch for ch in loc_label.lower() if ch.isalnum())[:8]

        count = min(limit, rng.randint(4, 7))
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
            email_prefix = rng.choice(["hello", "sales", "contact", "info", "projects"])
            emails = [f"{email_prefix}@{domain}"] if has_email else []

            is_indian_loc = any(
                token in expanded_query.query.lower()
                for token in (
                    "karnataka",
                    "bengaluru",
                    "mysuru",
                    "mangaluru",
                    "hubballi",
                    "belagavi",
                    "timber yard",
                    "jigani",
                    "peenya",
                    "maharashtra",
                    "tamil nadu",
                    "telangana",
                    "gujarat",
                )
            )
            if is_indian_loc:
                phone = f"+91 80 {rng.randint(2200, 4999)} {rng.randint(1000, 9999)}"
                street = f"#{rng.randint(12, 480)}, {loc_label}"
            else:
                phone = f"+1 ({rng.randint(210, 919)}) {rng.randint(200, 899)}-{rng.randint(1000, 9999)}"
                street = f"{rng.randint(100, 4800)} Market St, {loc_label}"

            rating = round(rng.uniform(4.1, 5.0), 1)
            reviews = rng.randint(28, 620)
            mod_text = f" ({expanded_query.modifier})" if expanded_query.modifier else ""

            leads.append(
                RawDiscoveryLead(
                    business_name=business_name,
                    category=kw_title,
                    website=website,
                    domain=domain,
                    phones=[phone],
                    emails=emails,
                    address=street,
                    location_query=expanded_query.location,
                    source_query=expanded_query.query,
                    provider="demo",
                    rating=rating,
                    review_count=reviews,
                    social_links={
                        "linkedin": f"https://linkedin.com/company/{domain_base}",
                    },
                    trade_hub=expanded_query.location,
                    summary=(
                        f"[Demo Lead] {business_name} is a {expanded_query.keyword} "
                        f"showroom{mod_text} located in {loc_label}."
                    ),
                )
            )

        return leads
