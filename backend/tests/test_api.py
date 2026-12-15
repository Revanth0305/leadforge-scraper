import asyncio
import httpx
import pytest

from app.main import app


@pytest.mark.asyncio
async def test_health_and_providers():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport, base_url="http://test", trust_env=False
    ) as client:
        resp = await client.get("/api/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

        prov = await client.get("/api/providers")
        assert prov.status_code == 200
        ids = [p["id"] for p in prov.json()]
        assert "demo" in ids
        assert "google_places" in ids


@pytest.mark.asyncio
async def test_demo_campaign_full_lifecycle_and_export():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport, base_url="http://test", trust_env=False
    ) as client:
        create = await client.post(
            "/api/campaigns",
            json={
                "name": "Test Solar Campaign",
                "keywords": ["solar installer"],
                "locations": ["Austin TX"],
                "modifiers": ["commercial"],
                "provider": "demo",
                "max_leads": 6,
                "enrich_websites": True,
                "verify_mx": True,
            },
        )
        assert create.status_code == 201
        cid = create.json()["id"]

        detail = None
        for _ in range(30):
            r = await client.get(f"/api/campaigns/{cid}")
            assert r.status_code == 200
            detail = r.json()
            if detail["status"] in ("completed", "failed"):
                break
            await asyncio.sleep(0.15)

        assert detail is not None
        assert detail["status"] == "completed"
        assert len(detail["leads"]) > 0
        assert any(ev["stage"] == "complete" for ev in detail["events"])

        csv_resp = await client.get(f"/api/campaigns/{cid}/export?format=csv")
        assert csv_resp.status_code == 200
        assert "Business Name,Category,Score" in csv_resp.text

        del_resp = await client.delete(f"/api/campaigns/{cid}")
        assert del_resp.status_code == 200
