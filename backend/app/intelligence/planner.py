from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass

from app.engine.matrix import ExpandedQuery
from app.intelligence.catalog import STATE_CITIES, TRADE_HUBS, VERTICAL_CATALOG


@dataclass
class TradeIntelligencePlan:
    state: str
    verticals: list[str]
    selected_tiers: list[str]
    cities_by_tier: dict[str, list[str]]
    hubs: list[dict[str, str]]
    brands: list[str]
    scale_proxies: list[str]
    queries: list[ExpandedQuery]


def _resolve_state_cities(state: str, tiers: list[str]) -> dict[str, list[str]]:
    clean_state = state.strip()
    matched_key = next(
        (k for k in STATE_CITIES if k.lower() == clean_state.lower()),
        None,
    )
    if matched_key:
        raw = STATE_CITIES[matched_key]
        return {
            tier: list(raw.get(tier, []))
            for tier in ("tier1", "tier2", "tier3")
            if tier in tiers
        }
    # Custom/unlisted state or city fallback
    return {"tier1": [clean_state]} if "tier1" in tiers else {"tier2": [clean_state]}


def _resolve_hubs(
    state: str,
    vertical_ids: list[str],
    allowed_cities: set[str],
) -> list[dict[str, str]]:
    state_lower = state.strip().lower()
    hubs: list[dict[str, str]] = []
    seen: set[str] = set()

    for vid in vertical_ids:
        for entry in TRADE_HUBS.get((state_lower, vid), []):
            city = entry["city"]
            if allowed_cities and city not in allowed_cities:
                continue
            key = f"{entry['hub'].lower()}|{city.lower()}"
            if key in seen:
                continue
            seen.add(key)
            hubs.append({**entry, "vertical": vid})
    return hubs


def build_trade_intelligence_plan(
    state: str,
    vertical_ids: list[str],
    tiers: list[str] | None = None,
    turnover_target: str = "enterprise_15cr",
    include_brands: bool = True,
    include_hubs: bool = True,
    max_queries: int = 36,
) -> TradeIntelligencePlan:
    """Build a zero-token deterministic market-cluster, brand-anchor, and sentence search plan."""
    selected_tiers = tiers or ["tier1", "tier2", "tier3"]
    valid_verticals = [v for v in vertical_ids if v in VERTICAL_CATALOG]
    if not valid_verticals:
        valid_verticals = ["tiles_sanitary"]

    cities_by_tier = _resolve_state_cities(state, selected_tiers)
    all_cities = [c for tier_list in cities_by_tier.values() for c in tier_list]
    hubs = _resolve_hubs(state, valid_verticals, set(all_cities)) if include_hubs else []

    brands: list[str] = []
    scale_proxies: list[str] = []
    for vid in valid_verticals:
        profile = VERTICAL_CATALOG[vid]
        if include_brands:
            for b in profile.brands:
                if b not in brands:
                    brands.append(b)
        proxies = (
            profile.luxury_proxies
            if turnover_target == "enterprise_15cr"
            else profile.wholesale_proxies
            if turnover_target == "wholesale"
            else profile.luxury_proxies[:2] + profile.wholesale_proxies[:2]
        )
        for p in proxies:
            if p not in scale_proxies:
                scale_proxies.append(p)

    # Deterministic seeded randomization so repeated sentence patterns stay varied & reproducible
    seed_src = f"{state.lower()}|{'/'.join(sorted(valid_verticals))}|{turnover_target}"
    seed = int(hashlib.sha256(seed_src.encode("utf-8")).hexdigest()[:8], 16)
    rng = random.Random(seed)

    queries: list[ExpandedQuery] = []
    seen_queries: set[str] = set()

    def _add_query(keyword: str, location: str, modifier: str, query_text: str) -> None:
        norm = " ".join(query_text.split()).strip()
        if not norm or norm.lower() in seen_queries or len(queries) >= max_queries:
            return
        seen_queries.add(norm.lower())
        queries.append(
            ExpandedQuery(
                keyword=keyword,
                location=location,
                modifier=modifier,
                query=norm,
            )
        )

    # 1. Famous Trade Hub queries (highest yield for dense industrial/showroom pockets)
    for hub in hubs:
        vid = hub["vertical"]
        profile = VERTICAL_CATALOG[vid]
        core = rng.choice(profile.core_terms)
        proxy = rng.choice(scale_proxies)
        _add_query(
            profile.name,
            f"{hub['hub']} {hub['city']}",
            proxy,
            f"{core} {proxy} in {hub['hub']} {hub['city']}",
        )
        if include_brands and profile.brands:
            brand = rng.choice(profile.brands)
            _add_query(
                profile.name,
                f"{hub['hub']} {hub['city']}",
                brand,
                f"{brand} authorized showroom {hub['hub']} {hub['city']}",
            )

    # 2. Tier 1 / Tier 2 / Tier 3 City + Turnover Proxy & Sentence Diversification
    for tier in ("tier1", "tier2", "tier3"):
        for city in cities_by_tier.get(tier, []):
            for vid in valid_verticals:
                profile = VERTICAL_CATALOG[vid]
                core = rng.choice(profile.core_terms)
                proxy = rng.choice(scale_proxies)
                templates = [
                    f"top {core} {proxy} in {city} {state}",
                    f"best {proxy} for {core} {city}",
                    f"multi brand {core} distributor {city} {state}",
                ]
                chosen = rng.choice(templates)
                _add_query(profile.name, city, proxy, chosen)

                if include_brands and profile.brands:
                    b1, b2 = rng.sample(profile.brands, k=min(2, len(profile.brands)))
                    _add_query(
                        profile.name,
                        city,
                        f"{b1} / {b2}",
                        f"{b1} {b2} dealer showroom in {city} {state}",
                    )

    # 3. Cross-vertical intersection queries when user selects 2+ verticals
    if len(valid_verticals) >= 2 and all_cities:
        v_names = [VERTICAL_CATALOG[v].core_terms[0] for v in valid_verticals[:2]]
        for city in all_cities[:6]:
            _add_query(
                "Cross-Vertical",
                city,
                "multi-vertical showroom",
                f"{v_names[0]} and {v_names[1]} flagship showroom {city} {state}",
            )

    return TradeIntelligencePlan(
        state=state.strip(),
        verticals=valid_verticals,
        selected_tiers=selected_tiers,
        cities_by_tier=cities_by_tier,
        hubs=hubs,
        brands=brands,
        scale_proxies=scale_proxies,
        queries=queries[:max_queries],
    )


def detect_lead_intelligence_tags(
    business_name: str,
    category: str,
    summary: str,
    source_query: str,
    target_verticals: list[str],
) -> dict[str, object]:
    """Tag matched brands, cross-vertical overlaps, and >15 Cr scale signals."""
    haystack = f"{business_name} {category} {summary} {source_query}".lower()

    matched_brands: list[str] = []
    matched_verticals: list[str] = []

    for vid, profile in VERTICAL_CATALOG.items():
        v_hit = False
        for brand in profile.brands:
            if brand.lower() in haystack:
                v_hit = True
                if brand not in matched_brands:
                    matched_brands.append(brand)
        for term in profile.core_terms:
            if any(word in haystack for word in term.split() if len(word) > 4):
                v_hit = True
        if v_hit and vid not in matched_verticals:
            matched_verticals.append(VERTICAL_CATALOG[vid].name)

    scale_signals = [
        "luxury",
        "experience centre",
        "experience center",
        "flagship",
        "exclusive",
        "multi-brand",
        "multi brand",
        "distributor",
        "super stockist",
        "galleria",
        "gallery",
        "studio",
    ]
    is_enterprise_proxy = any(sig in haystack for sig in scale_signals) or len(matched_brands) >= 2
    scale_label = (
        "₹15 Cr+ Proxy (Flagship/Multi-Brand)"
        if is_enterprise_proxy
        else "Standard Dealer"
    )

    return {
        "matched_brands": matched_brands[:6],
        "matched_verticals": matched_verticals[:4],
        "scale_signal": scale_label,
        "is_cross_vertical": len(matched_verticals) >= 2 or len(target_verticals) >= 2 and len(matched_brands) >= 2,
    }
