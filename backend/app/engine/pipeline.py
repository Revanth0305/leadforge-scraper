from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import AsyncGenerator

import httpx

from app.db import Database, db as default_db
from app.enrichment.crawler import enrich_lead_from_website
from app.enrichment.validator import deduplicate_leads, validate_and_finalize_leads
from app.engine.matrix import ExpandedQuery, expand_query_matrix
from app.intelligence.adaptive import extract_adaptive_followups
from app.intelligence.planner import (
    build_trade_intelligence_plan,
    is_brand_experience_centre,
)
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
    """Execute the 4-cycle lead scraping pipeline with Wave 2 adaptive discovery."""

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
        # CYCLE 1: Query Matrix / Trade & Geo Intelligence Expansion
        # ------------------------------------------------------------------
        query_budget = min(250, max(36, (payload.max_leads // 15) + 12))
        queries: list[ExpandedQuery]

        if payload.trade_mode:
            await emit(
                cycle=1,
                stage="matrix",
                status="running",
                message=(
                    f"Mapping Tier 1/2/3 cities & famous trade hubs for "
                    f"{payload.state} ({len(payload.verticals)} vertical(s))..."
                ),
                progress=5,
            )
            plan = build_trade_intelligence_plan(
                state=payload.state,
                vertical_ids=payload.verticals,
                tiers=payload.tiers,
                turnover_target=payload.turnover_target,
                include_brands=payload.include_brands,
                include_hubs=payload.include_hubs,
                include_experience_centres=payload.include_experience_centres,
                randomize=payload.randomize_sentences,
                custom_proxies=payload.custom_proxies,
                max_queries=query_budget,
            )
            queries = plan.queries
            all_cities = [c for cities in plan.cities_by_tier.values() for c in cities]
            store.update_campaign(campaign_id, total_queries=len(queries))
            await emit(
                cycle=1,
                stage="matrix",
                status="done",
                message=(
                    f"Mapped {len(all_cities)} cities, {len(plan.hubs)} trade hubs, "
                    f"{len(plan.brands)} brand anchors -> {len(queries)} Wave 1 sentences."
                ),
                progress=18,
                stats={
                    "total_queries": len(queries),
                    "cities_by_tier": plan.cities_by_tier,
                    "hubs_count": len(plan.hubs),
                    "brands_count": len(plan.brands),
                    "sample_queries": [q.query for q in queries[:5]],
                    "queries": [
                        {
                            "keyword": q.keyword,
                            "location": q.location,
                            "modifier": q.modifier,
                            "query": q.query,
                        }
                        for q in queries
                    ],
                },
            )
        else:
            await emit(
                cycle=1,
                stage="matrix",
                status="running",
                message="Expanding seed keywords into diverse showroom & distributor sentences...",
                progress=5,
            )
            queries = expand_query_matrix(
                keywords=payload.keywords,
                locations=payload.locations,
                modifiers=payload.modifiers,
                max_queries=query_budget,
                diversify_sentences=True,
                randomize=payload.randomize_sentences,
            )
            store.update_campaign(campaign_id, total_queries=len(queries))
            await emit(
                cycle=1,
                stage="matrix",
                status="done",
                message=f"Generated {len(queries)} Wave 1 search sentences across {max(len(payload.locations), 1)} location(s).",
                progress=18,
                stats={
                    "total_queries": len(queries),
                    "sample_queries": [q.query for q in queries[:5]],
                    "queries": [
                        {
                            "keyword": q.keyword,
                            "location": q.location,
                            "modifier": q.modifier,
                            "query": q.query,
                        }
                        for q in queries
                    ],
                },
            )

        # ------------------------------------------------------------------
        # CYCLE 2: Concurrent Discovery (Wave 1 + Adaptive Wave 2)
        # ------------------------------------------------------------------
        provider = resolve_provider(payload.provider, payload.api_keys)
        await emit(
            cycle=2,
            stage="discovery",
            status="running",
            message=(
                f"Wave 1: Concurrent discovery via '{payload.provider}' "
                f"(up to {payload.max_pages_per_query} page(s)/query)..."
            ),
            progress=22,
            stats={"provider": payload.provider},
        )

        discovered: list[RawDiscoveryLead] = []
        per_query_limit = max(10, min(60, payload.max_leads))
        sem_discovery = asyncio.Semaphore(4)
        completed_queries = 0
        lock = asyncio.Lock()

        async def _run_batch(
            batch_queries: list[ExpandedQuery],
            wave_label: str,
            start_pct: int,
            end_pct: int,
        ) -> None:
            nonlocal completed_queries
            total_in_wave = max(len(batch_queries), 1)
            wave_done = 0

            async def _run_one(eq: ExpandedQuery) -> None:
                nonlocal completed_queries, wave_done
                async with sem_discovery:
                    if len(discovered) >= payload.max_leads * 2:
                        return
                    hits = await provider.search(
                        eq,
                        limit=per_query_limit,
                        max_pages=payload.max_pages_per_query,
                    )
                    async with lock:
                        discovered.extend(hits)
                        completed_queries += 1
                        wave_done += 1
                        idx = wave_done
                        raw_total = len(discovered)
                    pct = start_pct + int((idx / total_in_wave) * (end_pct - start_pct))
                    await emit(
                        cycle=2,
                        stage="discovery",
                        status="running",
                        message=(
                            f"{wave_label} [{idx}/{total_in_wave}] '{eq.query}' -> "
                            f"{len(hits)} hits ({raw_total} raw total)."
                        ),
                        progress=min(pct, end_pct),
                        stats={
                            "query": eq.query,
                            "batch_count": len(hits),
                            "raw_total": raw_total,
                        },
                    )

            await asyncio.gather(*(_run_one(eq) for eq in batch_queries))

        await _run_batch(queries, "Wave 1", 22, 40)
        deduped_w1 = deduplicate_leads(discovered)

        # Wave 2: Adaptive self-learning follow-ups based on Wave 1 results
        followup_queries: list[ExpandedQuery] = []
        if payload.adaptive_followup and deduped_w1 and len(deduped_w1) < payload.max_leads:
            followup_budget = min(30, max(8, payload.max_leads // 25))
            followup_queries = extract_adaptive_followups(
                wave1_leads=deduped_w1,
                executed_queries=queries,
                target_verticals=payload.verticals,
                state=payload.state,
                max_followups=followup_budget,
                include_experience_centres=payload.include_experience_centres,
            )
            if followup_queries:
                store.update_campaign(
                    campaign_id,
                    total_queries=len(queries) + len(followup_queries),
                )
                await emit(
                    cycle=2,
                    stage="discovery",
                    status="running",
                    message=(
                        f"Wave 2 Adaptive Follow-Up: learned top localities & brands from Wave 1 -> "
                        f"spawning {len(followup_queries)} targeted follow-up sentences."
                    ),
                    progress=42,
                    stats={
                        "adaptive_count": len(followup_queries),
                        "adaptive_queries": [
                            {
                                "keyword": q.keyword,
                                "location": q.location,
                                "modifier": q.modifier,
                                "query": q.query,
                            }
                            for q in followup_queries
                        ],
                    },
                )
                await _run_batch(followup_queries, "Wave 2 (Adaptive)", 42, 51)

        deduped_all = deduplicate_leads(discovered)
        excluded_centres = 0
        if not payload.include_experience_centres:
            filtered = [
                item
                for item in deduped_all
                if not is_brand_experience_centre(
                    item.business_name,
                    item.category,
                    item.website,
                    item.summary,
                )
            ]
            excluded_centres = len(deduped_all) - len(filtered)
            deduped_all = filtered

        deduped = deduped_all[: payload.max_leads]
        wave2_added = max(0, len(deduped) - len(deduped_w1))
        filter_note = (
            f"; excluded {excluded_centres} brand experience centre(s)"
            if excluded_centres
            else ""
        )
        await emit(
            cycle=2,
            stage="discovery",
            status="done",
            message=(
                f"Discovery complete: {len(discovered)} raw hits synchronized into "
                f"{len(deduped)} unique businesses"
                + (f" (+{wave2_added} from Adaptive Wave 2)" if followup_queries else "")
                + f"{filter_note}."
            ),
            progress=52,
            stats={
                "raw_total": len(discovered),
                "unique_leads": len(deduped),
                "wave2_added": wave2_added,
                "excluded_experience_centres": excluded_centres,
            },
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
                message="Extracting structured contact profiles, brand signals & social links...",
                progress=68,
            )
            await asyncio.sleep(0.2)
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
        # CYCLE 4: MX Validation, Trade Tagging, Scoring & Persistence
        # ------------------------------------------------------------------
        await emit(
            cycle=4,
            stage="validation",
            status="running",
            message="Validating email MX records, tagging brand/scale signals, and saving leads...",
            progress=88,
        )
        final_leads = await validate_and_finalize_leads(
            campaign_id=campaign_id,
            raw_leads=enriched,
            verify_mx=payload.verify_mx,
            target_verticals=payload.verticals,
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
                f"Campaign finished! Saved {len(final_leads)} unique leads "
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
