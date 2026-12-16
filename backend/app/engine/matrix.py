from __future__ import annotations

import random
from dataclasses import dataclass


@dataclass(frozen=True)
class ExpandedQuery:
    keyword: str
    location: str
    modifier: str
    query: str


_CUSTOM_SENTENCE_TEMPLATES = (
    "{mod} {kw} {loc}",
    "top {kw} showroom in {loc}",
    "{kw} authorized distributor and dealer {loc}",
    "wholesale {kw} supplier in {loc}",
    "multi brand {kw} dealer near {loc}",
    "leading {kw} stockist in {loc}",
)


def expand_query_matrix(
    keywords: list[str],
    locations: list[str] | None = None,
    modifiers: list[str] | None = None,
    max_queries: int = 30,
    diversify_sentences: bool = False,
    randomize: bool = False,
) -> list[ExpandedQuery]:
    """Expand seed keywords, locations, and modifiers into deduplicated search queries."""
    clean_keywords = [k.strip() for k in keywords if k and k.strip()]
    clean_locations = [loc.strip() for loc in (locations or []) if loc and loc.strip()]
    clean_modifiers = [m.strip() for m in (modifiers or []) if m and m.strip()]

    if not clean_locations:
        clean_locations = [""]
    if not clean_modifiers:
        clean_modifiers = [""]

    seen: set[str] = set()
    queries: list[ExpandedQuery] = []

    def _append(kw: str, loc: str, mod: str, text: str) -> bool:
        composed = " ".join(text.split()).strip()
        normalized = composed.lower()
        if not composed or normalized in seen:
            return False
        seen.add(normalized)
        queries.append(
            ExpandedQuery(
                keyword=kw,
                location=loc,
                modifier=mod,
                query=composed,
            )
        )
        return len(queries) >= max_queries

    rng = random.SystemRandom() if randomize else None

    for kw in clean_keywords:
        for loc in clean_locations:
            for mod in clean_modifiers:
                parts = [p for p in (mod, kw, loc) if p]
                if _append(kw, loc, mod, " ".join(parts)):
                    return queries

                if diversify_sentences and loc:
                    extra_templates = list(_CUSTOM_SENTENCE_TEMPLATES[1:])
                    if rng:
                        rng.shuffle(extra_templates)
                    for tmpl in extra_templates:
                        sentence = tmpl.format(kw=kw, loc=loc, mod=mod)
                        if _append(kw, loc, mod or "Sentence Variator", sentence):
                            return queries

    return queries
