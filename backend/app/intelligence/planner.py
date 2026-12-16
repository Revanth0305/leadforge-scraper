from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass

from app.engine.matrix import ExpandedQuery
from app.intelligence.catalog import (
    GLOBAL_15CR_PROXIES,
    STATE_CITIES,
    TRADE_HUBS,
    VERTICAL_CATALOG,
)
from app.providers.base import extract_domain


EXPERIENCE_CENTRE_TERMS = (
    "experience centre",
    "experience center",
    "orientation centre",
    "orientation center",
    "flagship store",
    "flagship showroom",
    "flagship studio",
    "brand studio",
    "exclusive gallery",
    "display centre",
    "display center",
)

MANUFACTURER_DOMAINS = {
    "kohler.co.in",
    "kohler.com",
    "jaquar.com",
    "kajariaceramics.com",
    "kajaria.com",
    "somanyceramics.com",
    "centuryply.com",
    "greenply.com",
    "greenlam.com",
    "merinolaminates.com",
    "hettich.com",
    "hafeleindia.com",
    "hafele.com",
    "asianpaints.com",
    "havells.com",
    "philips.co.in",
    "toto.com",
    "grohe.co.in",
    "roca.in",
    "hindwarehomes.com",
}

INDEPENDENT_DEALER_FALLBACKS = (
    "multi-brand showroom",
    "authorized distributor",
    "wholesale dealer",
    "super stockist",
    "project supplier",
    "turnkey dealer",
    "main dealer",
)

_INTENT_PREFIXES = (
    "top",
    "leading",
    "best",
    "largest",
    "premier",
    "bulk",
)


def is_brand_experience_centre(
    business_name: str,
    category: str = "",
    website: str = "",
    summary: str = "",
) -> bool:
    """Detect brand-owned experience centres or official flagship showrooms to exclude."""
    haystack = f"{business_name} {category} {summary}".lower()
    if any(term in haystack for term in EXPERIENCE_CENTRE_TERMS):
        return True
    domain = extract_domain(website)
    if domain and any(domain == d or domain.endswith(f".{d}") for d in MANUFACTURER_DOMAINS):
        return True
    return False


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
    include_experience_centres: bool = True,
    randomize: bool = False,
    custom_proxies: list[str] | None = None,
    max_queries: int = 80,
) -> TradeIntelligencePlan:
    """Build a zero-token market-cluster, brand-anchor, and randomized sentence search plan."""
    selected_tiers = tiers or ["tier1", "tier2", "tier3"]
    valid_verticals = [v for v in vertical_ids if v in VERTICAL_CATALOG]
    if not valid_verticals:
        valid_verticals = ["tiles_sanitary"]

    cities_by_tier = _resolve_state_cities(state, selected_tiers)
    all_cities = [c for tier_list in cities_by_tier.values() for c in tier_list]
    hubs = _resolve_hubs(state, valid_verticals, set(all_cities)) if include_hubs else []

    brands: list[str] = []
    scale_proxies: list[str] = []

    def _allowed_proxy(p: str) -> bool:
        if include_experience_centres:
            return True
        low = p.lower()
        return not any(bad in low for bad in ("experience", "flagship", "exclusive gallery"))

    for cp in custom_proxies or []:
        cleaned = cp.strip()
        if cleaned and _allowed_proxy(cleaned) and cleaned not in scale_proxies:
            scale_proxies.append(cleaned)

    for vid in valid_verticals:
        profile = VERTICAL_CATALOG[vid]
        if include_brands:
            for b in profile.brands:
                if b not in brands:
                    brands.append(b)
        proxies = (
            profile.luxury_proxies + GLOBAL_15CR_PROXIES
            if turnover_target == "enterprise_15cr"
            else profile.wholesale_proxies
            if turnover_target == "wholesale"
            else profile.luxury_proxies[:3] + profile.wholesale_proxies[:3]
        )
        for p in proxies:
            if _allowed_proxy(p) and p not in scale_proxies:
                scale_proxies.append(p)

    if not scale_proxies:
        scale_proxies.extend(INDEPENDENT_DEALER_FALLBACKS)

    if randomize:
        rng: random.Random = random.SystemRandom()
    else:
        seed_src = (
            f"{state.lower()}|{'/'.join(sorted(valid_verticals))}|"
            f"{turnover_target}|{include_experience_centres}|{'/'.join(custom_proxies or [])}"
        )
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

    hubs_iter = list(hubs)
    if randomize:
        rng.shuffle(hubs_iter)

    # 1. Famous Trade Hub queries
    for hub in hubs_iter:
        vid = hub["vertical"]
        profile = VERTICAL_CATALOG[vid]
        terms = list(profile.core_terms)
        if randomize:
            rng.shuffle(terms)
        for core in terms[:2]:
            proxy = rng.choice(scale_proxies)
            _add_query(
                profile.name,
                f"{hub['hub']} {hub['city']}",
                proxy,
                f"{core} {proxy} in {hub['hub']} {hub['city']}",
            )
        if include_brands and profile.brands:
            brand_suffix = (
                "authorized showroom"
                if include_experience_centres
                else "multi-brand dealer"
            )
            for brand in rng.sample(profile.brands, k=min(3, len(profile.brands))):
                _add_query(
                    profile.name,
                    f"{hub['hub']} {hub['city']}",
                    brand,
                    f"{brand} {brand_suffix} {hub['hub']} {hub['city']}",
                )

    # 2. Tier 1 / Tier 2 / Tier 3 City + Turnover Proxy & Combinatorial Sentence Engine
    for tier in ("tier1", "tier2", "tier3"):
        city_list = list(cities_by_tier.get(tier, []))
        if randomize:
            rng.shuffle(city_list)
        for city in city_list:
            for vid in valid_verticals:
                profile = VERTICAL_CATALOG[vid]
                terms = list(profile.core_terms)
                if randomize:
                    rng.shuffle(terms)
                for core in terms[:3]:
                    proxy = rng.choice(scale_proxies)
                    lead_word = rng.choice(_INTENT_PREFIXES)
                    templates = [
                        f"{lead_word} {core} {proxy} in {city} {state}",
                        f"{proxy} for {core} near {city} {state}",
                        f"multi brand {core} distributor {city} {state}",
                        f"{core} wholesale and retail showroom in {city}",
                        f"established {core} {proxy} {city} {state}",
                    ]
                    _add_query(profile.name, city, proxy, rng.choice(templates))

                if include_brands and profile.brands:
                    sample_brands = rng.sample(profile.brands, k=min(4, len(profile.brands)))
                    for i in range(0, len(sample_brands), 2):
                        pair = sample_brands[i : i + 2]
                        label = " / ".join(pair)
                        dealer_phrase = (
                            "dealer showroom"
                            if include_experience_centres
                            else "multi-brand dealer"
                        )
                        _add_query(
                            profile.name,
                            city,
                            label,
                            f"{' '.join(pair)} {dealer_phrase} in {city} {state}",
                        )

    # 3. Cross-vertical intersection queries when user selects 2+ verticals
    if len(valid_verticals) >= 2 and all_cities:
        v_names = [VERTICAL_CATALOG[v].core_terms[0] for v in valid_verticals[:2]]
        showroom_phrase = (
            "flagship showroom" if include_experience_centres else "multi-brand dealer"
        )
        for city in all_cities[:10]:
            _add_query(
                "Cross-Vertical",
                city,
                "multi-vertical showroom",
                f"{v_names[0]} and {v_names[1]} {showroom_phrase} {city} {state}",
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
    rating: float | None = None,
    review_count: int | None = None,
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
        if v_hit and VERTICAL_CATALOG[vid].name not in matched_verticals:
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
        "c&f",
        "galleria",
        "gallery",
        "studio",
        "megastore",
        "emporium",
        "project supplier",
    ]
    high_review_signal = review_count is not None and review_count >= 150 and (rating or 0) >= 4.0
    is_enterprise_proxy = (
        any(sig in haystack for sig in scale_signals)
        or len(matched_brands) >= 2
        or high_review_signal
    )
    scale_label = (
        "₹15 Cr+ Proxy (Flagship/High-Volume)"
        if is_enterprise_proxy
        else "Standard Dealer"
    )

    return {
        "matched_brands": matched_brands[:6],
        "matched_verticals": matched_verticals[:4],
        "scale_signal": scale_label,
        "is_cross_vertical": len(matched_verticals) >= 2
        or (len(target_verticals) >= 2 and len(matched_brands) >= 2),
    }
