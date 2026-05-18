"""Integration tests for API — requires running DB + Redis."""
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from api.main import app
from api.middleware.auth import create_access_token


@pytest.fixture
def operator_token():
    return create_access_token("test_user", role="operator")


@pytest.fixture
def admin_token():
    return create_access_token("admin_user", role="admin")


@pytest.fixture
def auth_headers(operator_token):
    return {"Authorization": f"Bearer {operator_token}"}


@pytest.mark.asyncio
async def test_health_check():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        r = await client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_unauthenticated_order_rejected():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        r = await client.post("/orders/", json={
            "restaurant_id": "00000000-0000-0000-0000-000000000001",
            "customer_lat": 17.385,
            "customer_lng": 78.486,
        })
    assert r.status_code == 403  # no auth header


@pytest.mark.asyncio
async def test_metrics_endpoint():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        r = await client.get("/metrics")
    assert r.status_code == 200
    assert b"lmo_" in r.content or b"http_" in r.content


@pytest.mark.asyncio
async def test_live_metrics_requires_auth(auth_headers):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        r = await client.get("/metrics/live", headers=auth_headers)
    assert r.status_code == 200
    data = r.json()
    assert "total_active_agents" in data
