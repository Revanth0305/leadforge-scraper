from __future__ import annotations

import re
from collections import Counter

from app.engine.matrix import ExpandedQuery
from app.intelligence.catalog import VERTICAL_CATALOG
from app.models import RawDiscoveryLead


_GENERIC_ADDR_TOKENS = {
    "india",
    "karnataka",
    "maharashtra",
    "tamil nadu",
    "telangana",
    "gujarat",
    "kerala",
    "delhi",
    "road",
    "rd",
    "street",
    "st",
    "main road",
    "cross",
    "phase",
    "sector",
    "block",
    "floor",
    "ground floor",
    "first floor",
    "opp",
    "near",
}


def _extract_locality_candidates(leads: list[RawDiscoveryLead]) -> list[tuple[str, str]]:
    """Extract promising (locality, category_hint) pairs from Wave 1 addresses."""
    locality_counts: Counter[str] = Counter()
    locality_category: dict[str, str] = {}

    for lead in leads:
        if not lead.address:
            continue
        # Weight higher-rated or well-reviewed showrooms more strongly
        weight = 2 if (lead.rating or 0) >= 4.2 or (lead.review_count or 0) >= 50 else 1
        parts = [p.strip() for p in lead.address.split(",") if p.strip()]
        if len(parts) < 2:
            continue
        # Typical format: "#45, 100 Feet Rd, Indiranagar, Bengaluru, Karnataka 560038"
        # Look at middle segments (skipping house number at [0] and pincode/state at end)
        for seg in parts[1:-1]:
            cleaned = re.sub(r"\b\d{5,6}\b", "", seg).strip()
            cleaned = re.sub(r"^#?\d+[A-Za-z]?\s+", "", cleaned).strip()
            low = cleaned.lower()
            if len(cleaned) < 4 or len(cleaned) > 40:
                continue
            if low in _GENERIC_ADDR_TOKENS or any(ch.isdigit() for ch in cleaned[:3]):
                continue
            locality_counts[cleaned] += weight
            if cleaned not in locality_category and lead.category:
                locality_category[cleaned] = lead.category

    ranked = [loc for loc, _ in locality_counts.most_common(12)]
    return [(loc, locality_category.get(loc, "")) for loc in ranked]


def _extract_brand_and_category_hits(
    leads: list[RawDiscoveryLead],
    target_verticals: list[str],
) -> tuple[list[str], list[str]]:
    """Identify marquee brands and Google sub-categories observed in Wave 1 results."""
    brand_counts: Counter[str] = Counter()
    category_counts: Counter[str] = Counter()

    known_brands: list[str] = []
    for vid in target_verticals or list(VERTICAL_CATALOG.keys()):
        profile = VERTICAL_CATALOG.get(vid)
        if profile:
            known_brands.extend(profile.brands)
    if not known_brands:
        for profile in VERTICAL_CATALOG.values():
            known_brands.extend(profile.brands)

    for lead in leads:
        text = f"{lead.business_name} {lead.summary}".lower()
        for brand in known_brands:
            if brand.lower() in text:
                brand_counts[brand] += 1
        if lead.category and len(lead.category.strip()) >= 4:
            category_counts[lead.category.strip()] += 1

    top_brands = [b for b, _ in brand_counts.most_common(6)]
    top_categories = [c for c, _ in category_counts.most_common(4)]
    return top_brands, top_categories


def extract_adaptive_followups(
    wave1_leads: list[RawDiscoveryLead],
    executed_queries: list[ExpandedQuery],
    target_verticals: list[str] | None = None,
    state: str = "",
    max_followups: int = 20,
    include_experience_centres: bool = True,
) -> list[ExpandedQuery]:
    """Learn from Wave 1 Google results and synthesize targeted Wave 2 follow-up sentences."""
    if not wave1_leads or max_followups <= 0:
        return []

    seen = {q.query.strip().lower() for q in executed_queries}
    followups: list[ExpandedQuery] = []

    def _add(keyword: str, location: str, modifier: str, query_text: str) -> None:
        norm = " ".join(query_text.split()).strip()
        if not norm or norm.lower() in seen or len(followups) >= max_followups:
            return
        seen.add(norm.lower())
        followups.append(
            ExpandedQuery(
                keyword=keyword,
                location=location,
                modifier=modifier,
                query=norm,
            )
        )

    verticals = target_verticals or []
    localities = _extract_locality_candidates(wave1_leads)
    top_brands, top_categories = _extract_brand_and_category_hits(wave1_leads, verticals)

    primary_cat = (
        VERTICAL_CATALOG[verticals[0]].core_terms[0]
        if verticals and verticals[0] in VERTICAL_CATALOG
        else (top_categories[0] if top_categories else "showroom")
    )
    vertical_label = (
        VERTICAL_CATALOG[verticals[0]].name
        if verticals and verticals[0] in VERTICAL_CATALOG
        else (top_categories[0] if top_categories else "Adaptive")
    )

    # 1. Locality drill-down from real Wave 1 addresses
    for loc, cat_hint in localities:
        term = cat_hint.lower() if cat_hint else primary_cat
        loc_with_state = f"{loc} {state}".strip() if state and state.lower() not in loc.lower() else loc
        first_phrase = (
            f"authorized {term} flagship showroom in {loc_with_state}"
            if include_experience_centres
            else f"multi brand {term} dealer in {loc_with_state}"
        )
        _add(
            vertical_label,
            loc,
            "Adaptive: Locality",
            first_phrase,
        )
        _add(
            vertical_label,
            loc,
            "Adaptive: Distributor",
            f"{term} wholesale distributor and dealer {loc_with_state}",
        )

    # 2. Brand + Sub-category cross-drill on top locations
    top_locs = [loc for loc, _ in localities[:4]]
    if not top_locs and state:
        top_locs = [state]

    for brand in top_brands[:4]:
        for loc in top_locs[:2]:
            brand_phrase = (
                f"{brand} exclusive experience centre and dealer {loc}"
                if include_experience_centres
                else f"{brand} multi-brand dealer and distributor {loc}"
            )
            _add(
                vertical_label,
                loc,
                f"Adaptive Brand: {brand}",
                brand_phrase,
            )

    for cat in top_categories[:3]:
        for loc in top_locs[:2]:
            _add(
                cat,
                loc,
                "Adaptive: Category",
                f"largest {cat.lower()} luxury gallery in {loc}",
            )

    return followups[:max_followups]
