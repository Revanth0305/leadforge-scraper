from app.intelligence.planner import (
    build_trade_intelligence_plan,
    detect_lead_intelligence_tags,
)


def test_karnataka_trade_plan_discovers_tiers_and_timber_yard():
    plan = build_trade_intelligence_plan(
        state="Karnataka",
        vertical_ids=["plywood_veneer_laminates", "tiles_sanitary"],
        tiers=["tier1", "tier2", "tier3"],
        turnover_target="enterprise_15cr",
        include_brands=True,
        include_hubs=True,
        max_queries=30,
    )
    assert "Bengaluru" in plan.cities_by_tier["tier1"]
    assert "Mysuru" in plan.cities_by_tier["tier2"]
    assert "Shivamogga" in plan.cities_by_tier["tier3"]
    hub_names = [h["hub"] for h in plan.hubs]
    assert "Timber Yard Mysore Road" in hub_names
    assert "CenturyPly" in plan.brands
    assert "Kohler" in plan.brands
    assert len(plan.queries) > 10


def test_detect_lead_intelligence_tags_brands_and_scale():
    tags = detect_lead_intelligence_tags(
        business_name="Nandi Kohler & Jaquar Luxury Galleria",
        category="Tiles & Sanitaryware",
        summary="Flagship showroom for Kajaria tiles and Hettich hardware.",
        source_query="Kohler authorized showroom Banaswadi Bengaluru",
        target_verticals=["tiles_sanitary", "hardware"],
    )
    assert "Kohler" in tags["matched_brands"]
    assert "Jaquar" in tags["matched_brands"]
    assert "Hettich" in tags["matched_brands"]
    assert "₹15 Cr+ Proxy" in tags["scale_signal"]
    assert tags["is_cross_vertical"] is True
