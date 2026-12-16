from __future__ import annotations

import asyncio
import csv
import io
import uuid
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from app.auth import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.config import settings
from app.db import db
from app.engine.pipeline import run_campaign_pipeline, stream_campaign_events
from app.intelligence.catalog import STATE_CITIES, VERTICAL_CATALOG
from app.intelligence.planner import build_trade_intelligence_plan
from app.models import (
    AuthResponse,
    CampaignCreateRequest,
    CampaignDetail,
    CampaignSummary,
    LoginRequest,
    ProviderInfo,
    RegisterRequest,
    TradePlanRequest,
    TradePlanResponse,
    UserPublic,
)
from app.providers import list_provider_info


app = FastAPI(title=settings.app_name, version="2.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

_running_tasks: set[asyncio.Task] = set()


def _resolve_user_from_token(token_str: str | None) -> UserPublic:
    if not token_str:
        raise HTTPException(status_code=401, detail="Authentication required.")
    payload = decode_access_token(token_str)
    if not payload or not payload.get("sub"):
        raise HTTPException(status_code=401, detail="Invalid or expired session token.")
    user = db.get_user_by_id(str(payload["sub"]))
    if not user:
        raise HTTPException(status_code=401, detail="Account not found.")
    return user


def get_current_user(
    authorization: str | None = Header(default=None),
    token: str | None = Query(default=None),
) -> UserPublic:
    bearer = ""
    if authorization and authorization.lower().startswith("bearer "):
        bearer = authorization[7:].strip()
    return _resolve_user_from_token(bearer or token)


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "app": settings.app_name, "auth": "enabled"}


@app.post("/api/auth/register", response_model=AuthResponse, status_code=201)
async def register(payload: RegisterRequest) -> AuthResponse:
    existing = db.get_user_by_email(payload.email)
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    user_id = uuid.uuid4().hex[:12]
    user = db.create_user(
        user_id=user_id,
        email=payload.email,
        name=payload.name,
        company=payload.company,
        password_hash=hash_password(payload.password),
    )
    access_token = create_access_token(user.id, user.email)
    return AuthResponse(token=access_token, user=user)


@app.post("/api/auth/login", response_model=AuthResponse)
async def login(payload: LoginRequest) -> AuthResponse:
    row = db.get_user_by_email(payload.email)
    if not row or not verify_password(payload.password, row["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    user = UserPublic(
        id=row["id"],
        email=row["email"],
        name=row["name"],
        company=row["company"],
        created_at=row["created_at"],
    )
    access_token = create_access_token(user.id, user.email)
    return AuthResponse(token=access_token, user=user)


@app.get("/api/auth/me", response_model=UserPublic)
async def auth_me(current_user: UserPublic = Depends(get_current_user)) -> UserPublic:
    return current_user


@app.get("/api/providers", response_model=list[ProviderInfo])
async def get_providers() -> list[ProviderInfo]:
    return list_provider_info()


@app.get("/api/intelligence/catalog")
async def get_intelligence_catalog() -> dict:
    return {
        "states": list(STATE_CITIES.keys()),
        "verticals": [
            {
                "id": v.id,
                "name": v.name,
                "brands": list(v.brands),
            }
            for v in VERTICAL_CATALOG.values()
        ],
    }


@app.post("/api/intelligence/plan", response_model=TradePlanResponse)
async def preview_trade_plan(payload: TradePlanRequest) -> TradePlanResponse:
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
        max_queries=payload.max_queries,
    )
    return TradePlanResponse(
        state=plan.state,
        verticals=plan.verticals,
        cities_by_tier=plan.cities_by_tier,
        hubs=plan.hubs,
        brands=plan.brands,
        scale_proxies=plan.scale_proxies,
        sample_queries=[q.query for q in plan.queries],
        queries_detail=[
            {
                "keyword": q.keyword,
                "location": q.location,
                "modifier": q.modifier,
                "query": q.query,
            }
            for q in plan.queries
        ],
        total_queries=len(plan.queries),
    )


@app.post("/api/campaigns", response_model=CampaignSummary, status_code=201)
async def create_campaign(
    payload: CampaignCreateRequest,
    current_user: UserPublic = Depends(get_current_user),
) -> CampaignSummary:
    campaign_id = uuid.uuid4().hex[:10]
    stored_keywords = payload.keywords if payload.keywords else payload.verticals
    stored_locations = (
        payload.locations if payload.locations else ([payload.state] if payload.state else [])
    )
    stored_modifiers = (
        payload.modifiers
        if payload.modifiers
        else ([payload.turnover_target] if payload.trade_mode else [])
    )

    summary = db.create_campaign(
        campaign_id=campaign_id,
        user_id=current_user.id,
        name=payload.name.strip(),
        provider=payload.provider,
        keywords=stored_keywords,
        locations=stored_locations,
        modifiers=stored_modifiers,
        max_leads=payload.max_leads,
    )
    task = asyncio.create_task(run_campaign_pipeline(campaign_id, payload, db))
    _running_tasks.add(task)
    task.add_done_callback(_running_tasks.discard)
    return summary


@app.get("/api/campaigns", response_model=list[CampaignSummary])
async def list_campaigns(
    current_user: UserPublic = Depends(get_current_user),
) -> list[CampaignSummary]:
    return db.list_campaigns(user_id=current_user.id)


@app.get("/api/campaigns/{campaign_id}", response_model=CampaignDetail)
async def get_campaign(
    campaign_id: str,
    current_user: UserPublic = Depends(get_current_user),
) -> CampaignDetail:
    detail = db.get_campaign_detail(campaign_id, user_id=current_user.id)
    if not detail:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return detail


@app.delete("/api/campaigns/{campaign_id}")
async def delete_campaign(
    campaign_id: str,
    current_user: UserPublic = Depends(get_current_user),
) -> dict[str, bool]:
    deleted = db.delete_campaign(campaign_id, user_id=current_user.id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return {"deleted": True}


@app.get("/api/campaigns/{campaign_id}/events")
async def campaign_events(
    campaign_id: str,
    current_user: UserPublic = Depends(get_current_user),
) -> StreamingResponse:
    summary = db.get_campaign_summary(campaign_id, user_id=current_user.id)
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
    current_user: UserPublic = Depends(get_current_user),
):
    detail = db.get_campaign_detail(campaign_id, user_id=current_user.id)
    if not detail:
        raise HTTPException(status_code=404, detail="Campaign not found")

    safe_slug = (
        "".join(
            ch if ch.isalnum() or ch in ("-", "_") else "_"
            for ch in detail.name.lower()
        ).strip("_")
        or campaign_id
    )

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
            "Scale Signal",
            "Trade Hub",
            "Matched Brands",
            "Matched Verticals",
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
                lead.scale_signal,
                lead.trade_hub,
                "; ".join(lead.matched_brands),
                "; ".join(lead.matched_verticals),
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
