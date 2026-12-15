from app.engine.matrix import ExpandedQuery, expand_query_matrix
from app.intelligence.adaptive import extract_adaptive_followups
from app.models import RawDiscoveryLead


def test_custom_keyword_sentence_diversification():
    queries = expand_query_matrix(
        keywords=["sanitaryware dealer"],
        locations=["Bengaluru"],
        modifiers=["luxury"],
        max_queries=10,
        diversify_sentences=True,
    )
    texts = [q.query for q in queries]
    assert "luxury sanitaryware dealer Bengaluru" in texts
    assert "top sanitaryware dealer showroom in Bengaluru" in texts
    assert len(texts) >= 4


def test_adaptive_followup_learns_localities_and_brands_from_wave1():
    wave1 = [
        RawDiscoveryLead(
            business_name="Nandi Kohler & Jaquar Studio",
            category="Bathroom Supply Store",
            address="#12, 100 Feet Road, Indiranagar, Bengaluru, Karnataka 560038",
            rating=4.7,
            review_count=185,
            provider="google_places",
        ),
        RawDiscoveryLead(
            business_name="Apex Kajaria Galleria",
            category="Tile Store",
            address="#45, 100 Feet Road, Indiranagar, Bengaluru, Karnataka 560038",
            rating=4.5,
            review_count=90,
            provider="google_places",
        ),
    ]
    executed = [
        ExpandedQuery(
            keyword="Tiles & Sanitary",
            location="Bengaluru",
            modifier="luxury",
            query="luxury tiles showroom in Bengaluru Karnataka",
        )
    ]

    followups = extract_adaptive_followups(
        wave1_leads=wave1,
        executed_queries=executed,
        target_verticals=["tiles_sanitary"],
        state="Karnataka",
        max_followups=12,
    )
    assert len(followups) > 0
    joined = " | ".join(q.query.lower() for q in followups)
    assert "indiranagar" in joined
    assert "kohler" in joined or "jaquar" in joined or "kajaria" in joined
    assert all(q.query.lower() != executed[0].query.lower() for q in followups)
