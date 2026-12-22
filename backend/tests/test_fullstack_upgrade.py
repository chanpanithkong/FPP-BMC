"""Acceptance tests for srs-fullstack-builder additions: public storefront,
dashboard period filter, system health & backup export, double-entry journal,
trilingual locale preference, and Redis/DB sweep worker."""
import pytest


async def _login_admin(client) -> dict[str, str]:
    r = await client.post("/api/v1/auth/login", json={"username": "admin", "password": "Admin@2026!"})
    assert r.status_code == 200
    token = r.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_public_storefront_zero_pii(client):
    r = await client.get("/api/v1/public/storefront")
    assert r.status_code == 200
    body = r.json()["data"]
    assert "operator" in body
    assert "stats" in body
    assert "listings" in body
    assert "trending_provinces" in body
    assert "crops" in body
    assert "price_bulletins" in body
    # Ensure zero PII keys or confidential reserve_rate leak in storefront
    for item in body["listings"]:
        assert "phone" not in item
        assert "email" not in item
        assert "password_hash" not in item
    for auc in body["auctions"]:
        assert "reserve_rate" not in auc


@pytest.mark.asyncio
async def test_dashboard_periods_and_system_endpoints(client):
    headers = await _login_admin(client)
    for period in ("TODAY", "7D", "MTD", "YTD"):
        r = await client.get(f"/api/v1/dashboard/summary?period={period}", headers=headers)
        assert r.status_code == 200
        d = r.json()["data"]
        assert d["period"] == period
        assert "kpis" in d and "revenue_series" in d and "mix" in d

    health = await client.get("/api/v1/system/health", headers=headers)
    assert health.status_code == 200
    hd = health.json()["data"]
    assert "counts" in hd and "integrations" in hd and "backup" in hd
    names = {i["name"] for i in hd["integrations"]}
    assert {"DATABASE", "MINIO", "REDIS", "PG_BACKUP", "TELEGRAM"}.issubset(names)

    snap = await client.get("/api/v1/system/backup/export", headers=headers)
    assert snap.status_code == 200
    assert "application/json" in snap.headers.get("content-type", "")

    journal = await client.get("/api/v1/reports/journal", headers=headers)
    assert journal.status_code == 200
    jd = journal.json()["data"]
    assert jd["balanced"] is True
    assert all(t["debit"] == t["credit"] for t in jd["totals"])


@pytest.mark.asyncio
async def test_trilingual_preference_and_worker(client):
    headers = await _login_admin(client)
    r = await client.patch(
        "/api/v1/auth/me/language",
        json={"preferred_lang": "zh"},
        headers=headers,
    )
    assert r.status_code == 200
    assert r.json()["data"]["preferred_lang"] == "zh"

    r2 = await client.patch(
        "/api/v1/auth/me/language",
        json={"preferred_lang": "en"},
        headers=headers,
    )
    assert r2.status_code == 200

    from app.worker import run_sweep_once

    result = await run_sweep_once()
    assert isinstance(result, dict)
