import pytest
from httpx import AsyncClient

from app.main import app as asgi_app


@pytest.mark.asyncio
async def test_snapshot_cache_idempotent():
    async with AsyncClient(app=asgi_app, base_url="http://test") as ac:
        r1 = await ac.get("/v1/tickers/FOO/snapshot")
        assert r1.status_code == 200
        j1 = r1.json()

        r2 = await ac.get("/v1/tickers/FOO/snapshot")
        assert r2.status_code == 200
        j2 = r2.json()

        # responses should be equal (cached)
        assert j1 == j2
