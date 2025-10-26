import pytest
from httpx import AsyncClient

from app.main import app as asgi_app


@pytest.mark.asyncio
async def test_healthz():
    async with AsyncClient(app=asgi_app, base_url="http://test") as ac:
        r = await ac.get("/healthz")
    assert r.status_code == 200


@pytest.mark.asyncio
async def test_macro_snapshot():
    async with AsyncClient(app=asgi_app, base_url="http://test") as ac:
        r = await ac.get("/v1/macro/snapshot")
    assert r.status_code == 200
    j = r.json()
    assert "series" in j


@pytest.mark.asyncio
async def test_ticker_snapshot():
    async with AsyncClient(app=asgi_app, base_url="http://test") as ac:
        r = await ac.get("/v1/tickers/TSLA/snapshot")
    assert r.status_code == 200
    j = r.json()
    assert j.get("ticker") == "TSLA"
