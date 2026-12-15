from app.intelligence.catalog import VERTICAL_CATALOG
from app.intelligence.planner import (
    build_trade_intelligence_plan,
    detect_lead_intelligence_tags,
)


def test_sixorbit_14_verticals_registered():
    assert len(VERTICAL_CATALOG) == 14
    for expected in (
        "tiles_sanitary",
        "marble_granite",
        "hardware_fittings",
        "wood_surface",
        "lighting_electrical",
        "appliances_electronics",
        "glassware_crockery",
        "fabric",
        "garment",
        "home_decor",
        "dress_material",
        "food_fmcg",
        "raw_material_processing",
        "heavy_equipment",
    ):
        assert expected in VERTICAL_CATALOG


def test_karnataka_trade_plan_discovers_tiers_timber_yard_and_custom_proxies():
    plan = build_trade_intelligence_plan(
        state="Karnataka",
        vertical_ids=["wood_surface", "tiles_sanitary"],
        tiers=["tier1", "tier2", "tier3"],
        turnover_target="enterprise_15cr",
        include_brands=True,
        include_hubs=True,
        custom_proxies=["architectural galleria", "turnkey project dealer"],
        max_queries=80,
    )
    assert "Bengaluru" in plan.cities_by_tier["tier1"]
    assert "Mysuru" in plan.cities_by_tier["tier2"]
    assert "Shivamogga" in plan.cities_by_tier["tier3"]
    hub_names = [h["hub"] for h in plan.hubs]
    assert "Timber Yard Mysore Road" in hub_names
    assert "CenturyPly" in plan.brands
    assert "Kohler" in plan.brands
    assert "architectural galleria" in plan.scale_proxies
    assert len(plan.queries) > 20


def test_detect_lead_intelligence_tags_brands_and_scale():
    tags = detect_lead_intelligence_tags(
        business_name="Nandi Kohler & Jaquar Luxury Galleria",
        category="Tiles & Sanitary",
        summary="Flagship showroom for Kajaria tiles and Hettich hardware.",
        source_query="Kohler authorized showroom Banaswadi Bengaluru",
        target_verticals=["tiles_sanitary", "hardware_fittings"],
        rating=4.6,
        review_count=220,
    )
    assert "Kohler" in tags["matched_brands"]
    assert "Jaquar" in tags["matched_brands"]
    assert "Hettich" in tags["matched_brands"]
    assert "₹15 Cr+ Proxy" in tags["scale_signal"]
    assert tags["is_cross_vertical"] is True
