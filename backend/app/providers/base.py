from __future__ import annotations

from abc import ABC, abstractmethod
from urllib.parse import urlparse

from app.engine.matrix import ExpandedQuery
from app.models import RawDiscoveryLead


DIRECTORY_DOMAINS = {
    "yelp.com",
    "yellowpages.com",
    "bbb.org",
    "facebook.com",
    "instagram.com",
    "linkedin.com",
    "clutch.co",
    "g2.com",
    "crunchbase.com",
    "mapquest.com",
    "angi.com",
    "thumbtack.com",
    "tripadvisor.com",
    "wikipedia.org",
}


def extract_domain(url: str) -> str:
    if not url:
        return ""
    candidate = url if "://" in url else f"https://{url}"
    parsed = urlparse(candidate)
    host = (parsed.netloc or "").lower().strip()
    if host.startswith("www."):
        host = host[4:]
    return host.split(":")[0]


def is_directory_domain(domain: str) -> bool:
    if not domain:
        return False
    return any(domain == d or domain.endswith(f".{d}") for d in DIRECTORY_DOMAINS)


class DiscoveryProvider(ABC):
    """Base interface for all Google discovery strategies and custom scrapers."""

    provider_id: str = "base"

    @abstractmethod
    async def search(
        self,
        expanded_query: ExpandedQuery,
        limit: int = 20,
    ) -> list[RawDiscoveryLead]:
        """Run a single expanded query and return discovered raw leads."""
