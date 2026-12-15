from __future__ import annotations

import re
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from app.models import RawDiscoveryLead
from app.providers.base import extract_domain


EMAIL_RE = re.compile(r"\b[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}\b")
PHONE_RE = re.compile(
    r"(?:\+?\d{1,3}[\s.\-]?)?(?:\(?\d{3}\)?[\s.\-]?)?\d{3}[\s.\-]?\d{4}\b"
)

IGNORED_EMAIL_EXTENSIONS = (
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".svg",
    ".webp",
    ".css",
    ".js",
    ".woff",
    ".woff2",
)

IGNORED_EMAIL_DOMAINS = {
    "example.com",
    "domain.com",
    "email.com",
    "sentry.io",
    "wixpress.com",
    "w3.org",
    "schema.org",
    "yourdomain.com",
}

SOCIAL_PATTERNS = {
    "linkedin": "linkedin.com/",
    "twitter": "twitter.com/",
    "x": "x.com/",
    "instagram": "instagram.com/",
    "facebook": "facebook.com/",
}


def extract_contacts_from_html(html: str, base_url: str = "") -> dict:
    """Parse emails, phones, social links, and meta summary from HTML content."""
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ", strip=True)

    emails: list[str] = []
    phones: list[str] = []
    socials: dict[str, str] = {}
    contact_links: list[str] = []

    def _add_email(candidate: str) -> None:
        cleaned = candidate.strip().lower().rstrip(".,;:")
        if not cleaned or "@" not in cleaned:
            return
        if cleaned.endswith(IGNORED_EMAIL_EXTENSIONS):
            return
        domain_part = cleaned.split("@", 1)[1]
        if domain_part in IGNORED_EMAIL_DOMAINS:
            return
        if cleaned not in emails:
            emails.append(cleaned)

    def _add_phone(candidate: str) -> None:
        digits = re.sub(r"\D", "", candidate)
        if 7 <= len(digits) <= 15:
            cleaned = candidate.strip()
            if cleaned not in phones:
                phones.append(cleaned)

    for anchor in soup.find_all("a", href=True):
        href = str(anchor["href"]).strip()
        lower_href = href.lower()
        if lower_href.startswith("mailto:"):
            addr = href[7:].split("?")[0]
            _add_email(addr)
        elif lower_href.startswith("tel:"):
            _add_phone(href[4:].split("?")[0])
        else:
            for social_name, marker in SOCIAL_PATTERNS.items():
                if marker in lower_href and social_name not in socials:
                    socials[social_name] = href
            if base_url and any(
                kw in lower_href for kw in ("/contact", "/about", "/team", "/connect")
            ):
                resolved = urljoin(base_url, href)
                if extract_domain(resolved) == extract_domain(base_url):
                    if resolved not in contact_links:
                        contact_links.append(resolved)

    for match in EMAIL_RE.findall(text):
        _add_email(match)

    for match in PHONE_RE.findall(text):
        _add_phone(match)

    summary = ""
    meta_desc = soup.find("meta", attrs={"name": re.compile(r"^description$", re.I)})
    if meta_desc and meta_desc.get("content"):
        summary = str(meta_desc["content"]).strip()[:280]
    elif soup.title and soup.title.string:
        summary = soup.title.string.strip()[:200]

    return {
        "emails": emails[:6],
        "phones": phones[:4],
        "social_links": socials,
        "contact_links": contact_links[:2],
        "summary": summary,
    }


async def enrich_lead_from_website(
    lead: RawDiscoveryLead,
    client: httpx.AsyncClient,
) -> RawDiscoveryLead:
    """Fetch homepage and up to 2 contact/about pages to enrich emails, phones, and socials."""
    if not lead.website or lead.provider == "demo":
        return lead

    url = lead.website if "://" in lead.website else f"https://{lead.website}"
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return lead

    merged_emails = list(lead.emails)
    merged_phones = list(lead.phones)
    merged_socials = dict(lead.social_links)
    summary = lead.summary

    visited: set[str] = set()
    to_visit = [url]

    while to_visit and len(visited) < 3:
        target = to_visit.pop(0)
        if target in visited:
            continue
        visited.add(target)

        try:
            resp = await client.get(target, follow_redirects=True)
            if resp.status_code >= 400 or "text/html" not in resp.headers.get("content-type", ""):
                continue
        except Exception:
            continue

        extracted = extract_contacts_from_html(resp.text, base_url=str(resp.url))
        for email in extracted["emails"]:
            if email not in merged_emails:
                merged_emails.append(email)
        for phone in extracted["phones"]:
            if phone not in merged_phones:
                merged_phones.append(phone)
        for k, v in extracted["social_links"].items():
            merged_socials.setdefault(k, v)
        if not summary and extracted["summary"]:
            summary = extracted["summary"]

        if len(visited) == 1:
            for link in extracted["contact_links"]:
                if link not in visited:
                    to_visit.append(link)

    return lead.model_copy(
        update={
            "emails": merged_emails[:6],
            "phones": merged_phones[:4],
            "social_links": merged_socials,
            "summary": summary,
        }
    )
