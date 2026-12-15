from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import AsyncGenerator

import httpx

from app.db import Database, db as default_db
from app.enrichment.crawler import enrich_lead_from_website
from app.enrichment.validator import deduplicate_leads, validate_and_finalize_leads
from app.engine.matrix import expand_query_matrix
from app.models import CampaignCreateRequest, CycleEvent, RawDiscoveryLead
from app.providers import resolve_provider


class EventBroker:
    """In-memory pub/sub broker streaming CycleEvents to live SSE subscribers."""

    def __init__(self) -> None:
        self._subscribers: dict[str, list[asyncio.Queue[CycleEvent | None]]] = defaultdict(list)

    def subscribe(self, campaign_id: str) -> asyncio.Queue[CycleEvent | None]:
        q: asyncio.Queue[CycleEvent | None] = asyncio.Queue()
        self._subscribers[campaign_id].append(q)
        return q

    def unsubscribe(self, campaign_id: str, queue: asyncio.Queue[CycleEvent | None]) -> None:
        subs = self._subscribers.get(campaign_id, [])
        if queue in subs:
            subs.remove(queue)
        if not subs and campaign_id in self._subscribers:
            del self._subscribers[campaign_id]

    async def publish(self, event: CycleEvent) -> None:
        for q in list(self._subscribers.get(event.campaign_id, [])):
            await q.put(event)

    async def close(self, campaign_id: str) -> None:
        for q in list(self._subscribers.get(campaign_id, [])):
            await q.put(None)


broker = EventBroker()


async def run_campaign_pipeline(
    campaign_id: str,
    payload: CampaignCreateRequest,
    store: Database = default_db,
) -> None:
    """Execute the 4-cycle lead scraping pipeline and emit live progress events."""

    async def emit(
        cycle: int,
        stage: str,
        status: str,
        message: str,
        progress: int,
        stats: dict | None = None,
    ) -> None:
        event = CycleEvent(
            campaign_id=campaign_id,
            cycle=cycle,
            stage=stage,  # type: ignore[arg-type]
            status=status,  # type: ignore[arg-type]
            message=message,
            progress=progress,
            stats=stats or {},
        )
        store.add_event(event)
        await broker.publish(event)

    try:
        store.update_campaign(campaign_id, status="running")

        # ------------------------------------------------------------------
        # CYCLE 1: Query Matrix Expansion
        # ------------------------------------------------------------------
        await emit(
            cycle=1,
            stage="matrix",
            status="running",
            message="Expanding seed keywords, locations, and modifiers into search matrix...",
            progress=5,
        )
        queries = expand_query_matrix(
            keywords=payload.keywords,
            locations=payload.locations,
            modifiers=payload.modifiers,
            max_queries=30,
        )
        store.update_campaign(campaign_id, total_queries=len(queries))
        await emit(
            cycle=1,
            stage="matrix",
            status="done",
            message=f"Generated {len(queries)} targeted search queries across {max(len(payload.locations), 1)} location(s).",
            progress=18,
            stats={"total_queries": len(queries), "sample_queries": [q.query for q in queries[:5]]},
        )

        # ------------------------------------------------------------------
        # CYCLE 2: Google Discovery
        # ------------------------------------------------------------------
        provider = resolve_provider(payload.provider, payload.api_keys)
        await emit(
            cycle=2,
            stage="discovery",
            status="running",
            message=f"Starting Google discovery via '{payload.provider}' provider...",
            progress=22,
            stats={"provider": payload.provider},
        )

        discovered: list[RawDiscoveryLead] = []
        per_query_limit = max(5, min(20, payload.max_leads))

        for idx, eq in enumerate(queries, start=1):
            if len(discovered) >= payload.max_leads:
                break
            batch = await provider.search(eq, limit=per_query_limit)
            discovered.extend(batch)
            progress = 22 + int((idx / max(len(queries), 1)) * 28)
            await emit(
                cycle=2,
                stage="discovery",
                status="running",
                message=f"Query [{idx}/{len(queries)}] '{eq.query}' returned {len(batch)} candidates ({len(discovered)} total).",
                progress=min(progress, 50),
                stats={"query": eq.query, "batch_count": len(batch), "raw_total": len(discovered)},
            )

        deduped = deduplicate_leads(discovered)[: payload.max_leads]
        await emit(
            cycle=2,
            stage="discovery",
            status="done",
            message=f"Discovery complete: {len(discovered)} raw hits narrowed to {len(deduped)} unique businesses.",
            progress=52,
            stats={"raw_total": len(discovered), "unique_leads": len(deduped)},
        )

        # ------------------------------------------------------------------
        # CYCLE 3: Website Crawling & Contact Enrichment
        # ------------------------------------------------------------------
        enriched: list[RawDiscoveryLead] = []
        if payload.enrich_websites and deduped and payload.provider != "demo":
            await emit(
                cycle=3,
                stage="enrichment",
                status="running",
                message=f"Crawling {len(deduped)} company websites for emails, phones, and social profiles...",
                progress=55,
            )
            sem = asyncio.Semaphore(6)
            headers = {
                "User-Agent": "LeadForgeBot/1.0 (+https://github.com/Revanth0305/leadforge-scraper)"
            }
            async with httpx.AsyncClient(timeout=7.0, headers=headers) as client:
                completed = 0

                async def _crawl_one(item: RawDiscoveryLead) -> RawDiscoveryLead:
                    nonlocal completed
                    async with sem:
                        res = await enrich_lead_from_website(item, client)
                        completed += 1
                        if completed % 5 == 0 or completed == len(deduped):
                            pct = 55 + int((completed / len(deduped)) * 25)
                            await emit(
                                cycle=3,
                                stage="enrichment",
                                status="running",
                                message=f"Enriched {completed}/{len(deduped)} websites...",
                                progress=min(pct, 80),
                                stats={"enriched": completed, "total": len(deduped)},
                            )
                        return res

                enriched = list(await asyncio.gather(*(_crawl_one(item) for item in deduped)))
        else:
            await emit(
                cycle=3,
                stage="enrichment",
                status="running",
                message="Extracting structured contact profiles & social links...",
                progress=68,
            )
            await asyncio.sleep(0.35)
            enriched = deduped

        email_hits = sum(1 for item in enriched if item.emails)
        await emit(
            cycle=3,
            stage="enrichment",
            status="done",
            message=f"Enrichment complete: discovered contact emails for {email_hits}/{len(enriched)} businesses.",
            progress=82,
            stats={"enriched_total": len(enriched), "with_emails": email_hits},
        )

        # ------------------------------------------------------------------
        # CYCLE 4: MX Validation, Scoring & Persistence
        # ------------------------------------------------------------------
        await emit(
            cycle=4,
            stage="validation",
            status="running",
            message="Validating email MX records, scoring reachability, and saving leads...",
            progress=88,
        )
        final_leads = await validate_and_finalize_leads(
            campaign_id=campaign_id,
            raw_leads=enriched,
            verify_mx=payload.verify_mx,
        )
        store.save_leads(final_leads)

        emails_found = sum(1 for lead in final_leads if lead.primary_email)
        mx_verified = sum(1 for lead in final_leads if lead.email_status == "verified_mx")

        store.update_campaign(
            campaign_id,
            status="completed",
            total_leads=len(final_leads),
            emails_found=emails_found,
            mx_verified=mx_verified,
        )

        await emit(
            cycle=4,
            stage="complete",
            status="done",
            message=(
                f"Campaign finished! Saved {len(final_leads)} leads "
                f"({emails_found} emails, {mx_verified} MX-verified)."
            ),
            progress=100,
            stats={
                "total_leads": len(final_leads),
                "emails_found": emails_found,
                "mx_verified": mx_verified,
            },
        )
    except Exception as exc:
        store.update_campaign(campaign_id, status="failed", error_message=str(exc))
        await emit(
            cycle=4,
            stage="error",
            status="error",
            message=f"Pipeline failed: {exc}",
            progress=100,
            stats={"error": str(exc)},
        )
    finally:
        await broker.close(campaign_id)


async def stream_campaign_events(
    campaign_id: str,
    store: Database = default_db,
) -> AsyncGenerator[str, None]:
    """Yield Server-Sent Events (SSE) for existing and live cycle events."""
    queue = broker.subscribe(campaign_id)
    try:
        detail = store.get_campaign_detail(campaign_id)
        if detail:
            for ev in detail.events:
                yield f"data: {ev.model_dump_json()}\n\n"
            if detail.status in ("completed", "failed"):
                return

        while True:
            event = await queue.get()
            if event is None:
                break
            yield f"data: {event.model_dump_json()}\n\n"
            if event.stage in ("complete", "error"):
                break
    finally:
        broker.unsubscribe(campaign_id, queue)
