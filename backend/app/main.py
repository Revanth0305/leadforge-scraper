from __future__ import annotations

import asyncio
import csv
import io
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.db import db
from app.engine.pipeline import run_campaign_pipeline, stream_campaign_events
from app.models import CampaignCreateRequest, CampaignDetail, CampaignSummary, ProviderInfo
from app.providers import list_provider_info


app = FastAPI(title=settings.app_name, version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_running_tasks: set[asyncio.Task] = set()


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "app": settings.app_name}


@app.get("/api/providers", response_model=list[ProviderInfo])
async def get_providers() -> list[ProviderInfo]:
    return list_provider_info()


@app.post("/api/campaigns", response_model=CampaignSummary, status_code=201)
async def create_campaign(payload: CampaignCreateRequest) -> CampaignSummary:
    campaign_id = uuid.uuid4().hex[:10]
    summary = db.create_campaign(
        campaign_id=campaign_id,
        name=payload.name.strip(),
        provider=payload.provider,
        keywords=payload.keywords,
        locations=payload.locations,
        modifiers=payload.modifiers,
        max_leads=payload.max_leads,
    )
    task = asyncio.create_task(run_campaign_pipeline(campaign_id, payload, db))
    _running_tasks.add(task)
    task.add_done_callback(_running_tasks.discard)
    return summary


@app.get("/api/campaigns", response_model=list[CampaignSummary])
async def list_campaigns() -> list[CampaignSummary]:
    return db.list_campaigns()


@app.get("/api/campaigns/{campaign_id}", response_model=CampaignDetail)
async def get_campaign(campaign_id: str) -> CampaignDetail:
    detail = db.get_campaign_detail(campaign_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return detail


@app.delete("/api/campaigns/{campaign_id}")
async def delete_campaign(campaign_id: str) -> dict[str, bool]:
    deleted = db.delete_campaign(campaign_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return {"deleted": True}


@app.get("/api/campaigns/{campaign_id}/events")
async def campaign_events(campaign_id: str) -> StreamingResponse:
    summary = db.get_campaign_summary(campaign_id)
    if not summary:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return StreamingResponse(
        stream_campaign_events(campaign_id, db),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/api/campaigns/{campaign_id}/export")
async def export_campaign(
    campaign_id: str,
    format: str = Query(default="csv", pattern="^(csv|json)$"),
):
    detail = db.get_campaign_detail(campaign_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Campaign not found")

    safe_slug = "".join(
        ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in detail.name.lower()
    ).strip("_") or campaign_id

    if format == "json":
        return JSONResponse(
            content=[lead.model_dump() for lead in detail.leads],
            headers={"Content-Disposition": f'attachment; filename="{safe_slug}_leads.json"'},
        )

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Business Name",
            "Category",
            "Score",
            "Primary Email",
            "Email Status",
            "All Emails",
            "Primary Phone",
            "All Phones",
            "Website",
            "Domain",
            "Address",
            "Rating",
            "Reviews",
            "LinkedIn",
            "Source Query",
            "Provider",
            "Summary",
        ]
    )
    for lead in detail.leads:
        writer.writerow(
            [
                lead.business_name,
                lead.category,
                lead.score,
                lead.primary_email,
                lead.email_status,
                "; ".join(lead.emails),
                lead.primary_phone,
                "; ".join(lead.phones),
                lead.website,
                lead.domain,
                lead.address,
                lead.rating if lead.rating is not None else "",
                lead.review_count if lead.review_count is not None else "",
                lead.social_links.get("linkedin", ""),
                lead.source_query,
                lead.provider,
                lead.summary,
            ]
        )

    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{safe_slug}_leads.csv"'},
    )


def _resolve_static_dir() -> Path | None:
    if settings.static_dir:
        candidate = Path(settings.static_dir)
        if candidate.is_dir():
            return candidate
    repo_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if repo_dist.is_dir():
        return repo_dist
    return None


_static_dir = _resolve_static_dir()
if _static_dir:
    assets_dir = _static_dir / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found")
        target = _static_dir / full_path
        if full_path and target.is_file():
            return FileResponse(target)
        return FileResponse(_static_dir / "index.html")
