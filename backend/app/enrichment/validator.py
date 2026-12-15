from __future__ import annotations

import asyncio
import re
import uuid
from datetime import datetime, timezone

import dns.resolver

from app.intelligence.planner import detect_lead_intelligence_tags
from app.models import EmailStatus, LeadRecord, RawDiscoveryLead
from app.providers.base import extract_domain


def deduplicate_leads(raw_leads: list[RawDiscoveryLead]) -> list[RawDiscoveryLead]:
    """Merge duplicate businesses by root domain or normalized business name + phone."""
    seen: dict[str, RawDiscoveryLead] = {}

    for lead in raw_leads:
        domain = lead.domain or extract_domain(lead.website)
        phone_key = re.sub(r"\D", "", lead.phones[0])[-10:] if lead.phones else ""
        name_key = re.sub(r"[^a-z0-9]", "", lead.business_name.lower())
        dedupe_key = domain or f"{name_key}:{phone_key}"

        if dedupe_key not in seen:
            seen[dedupe_key] = lead.model_copy(update={"domain": domain})
            continue

        existing = seen[dedupe_key]
        merged_emails = list(dict.fromkeys(existing.emails + lead.emails))
        merged_phones = list(dict.fromkeys(existing.phones + lead.phones))
        merged_socials = {**lead.social_links, **existing.social_links}
        seen[dedupe_key] = existing.model_copy(
            update={
                "emails": merged_emails,
                "phones": merged_phones,
                "social_links": merged_socials,
                "website": existing.website or lead.website,
                "address": existing.address or lead.address,
                "summary": existing.summary or lead.summary,
                "trade_hub": existing.trade_hub or lead.trade_hub,
                "rating": existing.rating if existing.rating is not None else lead.rating,
                "review_count": (
                    existing.review_count
                    if existing.review_count is not None
                    else lead.review_count
                ),
            }
        )

    return list(seen.values())


def check_mx_sync(domain: str) -> bool:
    """Synchronously check whether a domain has valid DNS MX records."""
    if not domain:
        return False
    try:
        resolver = dns.resolver.Resolver()
        resolver.lifetime = 3.0
        answers = resolver.resolve(domain, "MX")
        return len(answers) > 0
    except Exception:
        return False


def compute_lead_score(
    primary_email: str,
    email_status: EmailStatus,
    primary_phone: str,
    website: str,
    rating: float | None,
    social_links: dict[str, str],
) -> int:
    score = 0
    if primary_email:
        score += 35
    if email_status == "verified_mx":
        score += 20
    if primary_phone:
        score += 20
    if website:
        score += 15
    if (rating is not None and rating >= 4.0) or social_links:
        score += 10
    return min(score, 100)


async def validate_and_finalize_leads(
    campaign_id: str,
    raw_leads: list[RawDiscoveryLead],
    verify_mx: bool = True,
    target_verticals: list[str] | None = None,
) -> list[LeadRecord]:
    """Check MX deliverability, attach trade intelligence tags, score leads, and build LeadRecord rows."""
    mx_cache: dict[str, bool] = {}

    async def _resolve_mx(email_domain: str, is_demo: bool) -> EmailStatus:
        if is_demo:
            return "verified_mx"
        if not verify_mx:
            return "unverified"
        if email_domain not in mx_cache:
            mx_cache[email_domain] = await asyncio.to_thread(check_mx_sync, email_domain)
        return "verified_mx" if mx_cache[email_domain] else "no_mx"

    now = datetime.now(timezone.utc).isoformat()
    finalized: list[LeadRecord] = []

    for raw in raw_leads:
        primary_email = raw.emails[0] if raw.emails else ""
        primary_phone = raw.phones[0] if raw.phones else ""
        if primary_email:
            email_domain = primary_email.split("@", 1)[1].lower()
            email_status = await _resolve_mx(email_domain, is_demo=(raw.provider == "demo"))
        else:
            email_status = "none"

        score = compute_lead_score(
            primary_email=primary_email,
            email_status=email_status,
            primary_phone=primary_phone,
            website=raw.website,
            rating=raw.rating,
            social_links=raw.social_links,
        )

        intel = detect_lead_intelligence_tags(
            business_name=raw.business_name,
            category=raw.category,
            summary=raw.summary,
            source_query=raw.source_query,
            target_verticals=target_verticals or [],
            rating=raw.rating,
            review_count=raw.review_count,
        )

        finalized.append(
            LeadRecord(
                id=uuid.uuid4().hex[:12],
                campaign_id=campaign_id,
                business_name=raw.business_name,
                category=raw.category,
                website=raw.website,
                domain=raw.domain or extract_domain(raw.website),
                emails=raw.emails,
                primary_email=primary_email,
                email_status=email_status,
                phones=raw.phones,
                primary_phone=primary_phone,
                address=raw.address,
                location_query=raw.location_query,
                source_query=raw.source_query,
                provider=raw.provider,
                rating=raw.rating,
                review_count=raw.review_count,
                social_links=raw.social_links,
                summary=raw.summary,
                trade_hub=raw.trade_hub or raw.location_query,
                matched_brands=list(intel["matched_brands"]),  # type: ignore[arg-type]
                matched_verticals=list(intel["matched_verticals"]),  # type: ignore[arg-type]
                scale_signal=str(intel["scale_signal"]),
                score=score,
                created_at=now,
            )
        )

    finalized.sort(key=lambda item: (-item.score, item.business_name.lower()))
    return finalized
