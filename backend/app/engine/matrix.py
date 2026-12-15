from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ExpandedQuery:
    keyword: str
    location: str
    modifier: str
    query: str


def expand_query_matrix(
    keywords: list[str],
    locations: list[str] | None = None,
    modifiers: list[str] | None = None,
    max_queries: int = 30,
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

    for kw in clean_keywords:
        for loc in clean_locations:
            for mod in clean_modifiers:
                parts = [p for p in (mod, kw, loc) if p]
                composed = " ".join(parts)
                normalized = composed.lower()
                if normalized in seen:
                    continue
                seen.add(normalized)
                queries.append(
                    ExpandedQuery(
                        keyword=kw,
                        location=loc,
                        modifier=mod,
                        query=composed,
                    )
                )
                if len(queries) >= max_queries:
                    return queries

    return queries
