from app.intelligence.planner import (
    build_trade_intelligence_plan,
    is_brand_experience_centre,
)
from app.models import RuntimeApiKeys
from app.providers import list_provider_info, resolve_provider
from app.providers.serper import SerperMapsProvider


def test_serper_provider_registered_and_configured():
    infos = list_provider_info(RuntimeApiKeys(serper_api_key="test_serper_key"))
    serper = next(p for p in infos if p.id == "serper")
    assert serper.configured is True
    resolved = resolve_provider("serper", RuntimeApiKeys(serper_api_key="test_serper_key"))
    assert isinstance(resolved, SerperMapsProvider)


def test_experience_centre_exclusion_query_and_post_filter():
    plan = build_trade_intelligence_plan(
        state="Karnataka",
        vertical_ids=["tiles_sanitary"],
        include_experience_centres=False,
        randomize=True,
        max_queries=30,
    )
    joined_proxies = " | ".join(plan.scale_proxies).lower()
    joined_queries = " | ".join(q.query.lower() for q in plan.queries)
    assert "experience centre" not in joined_proxies
    assert "flagship" not in joined_proxies
    assert "experience centre" not in joined_queries
    assert "flagship" not in joined_queries

    assert is_brand_experience_centre("Kohler Experience Centre Bengaluru") is True
    assert is_brand_experience_centre("Jaquar Orientation Centre", website="https://jaquar.com") is True
    assert is_brand_experience_centre("Nandi Tiles", website="https://www.kohler.co.in/showroom") is True
    assert is_brand_experience_centre(
        "Apex Multi-Brand Tiles & Sanitary Showroom",
        website="https://apextilesblr.com",
    ) is False
