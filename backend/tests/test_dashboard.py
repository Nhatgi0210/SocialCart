"""Unit and HTTP ASGI tests for dashboard-service and Gateway routing (simulated DB/Redis)."""
import sys
from datetime import datetime, timezone
from unittest.mock import AsyncMock
from uuid import uuid4

import fakeredis.aioredis
import httpx
import pytest
from sqlalchemy.exc import OperationalError

from shared.auth import Sessions, issue_access
from shared.db.session import get_session
from tests.conftest import load_service
from tests.test_auth import rsa_keys  # noqa: F401


def test_vietnam_day_bounds_midnight_boundary():
    service = load_service("dashboard-service")

    # 2026-10-19T16:59:59Z is 2026-10-19 23:59:59 +07:00
    date_before, start_before, end_before = service.vietnam_day_bounds(
        datetime(2026, 10, 19, 16, 59, 59, tzinfo=timezone.utc)
    )
    assert date_before == "2026-10-19"
    assert start_before == datetime(2026, 10, 18, 17, 0, 0)
    assert end_before == datetime(2026, 10, 19, 17, 0, 0)

    # 2026-10-19T17:00:00Z is 2026-10-20 00:00:00 +07:00
    date_after, start_after, end_after = service.vietnam_day_bounds(
        datetime(2026, 10, 19, 17, 0, 0, tzinfo=timezone.utc)
    )
    assert date_after == "2026-10-20"
    assert start_after == datetime(2026, 10, 19, 17, 0, 0)
    assert end_after == datetime(2026, 10, 20, 17, 0, 0)


@pytest.mark.asyncio
async def test_dashboard_stats_gateway_auth_and_503(monkeypatch, rsa_keys):
    redis = fakeredis.aioredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr("shared.inbox_http.Redis.from_url", lambda *_args, **_kwargs: redis)
    service = load_service("dashboard-service", fresh=True)
    gateway = load_service("api-gateway")
    actor, sid = str(uuid4()), str(uuid4())
    await Sessions(redis).create(actor, sid)

    db = AsyncMock()
    db.scalar.side_effect = [3, 1, 4, 2, 5]

    async def db_session():
        yield db

    service.app.dependency_overrides[get_session] = db_session
    monkeypatch.setattr(gateway, "get_redis", lambda: redis)
    original_client = httpx.AsyncClient
    monkeypatch.setattr(
        gateway.httpx,
        "AsyncClient",
        lambda **kwargs: original_client(transport=httpx.ASGITransport(app=service.app), **kwargs),
    )

    try:
        async with original_client(transport=httpx.ASGITransport(app=gateway.app), base_url="http://gateway") as client:
            unauth = await client.get("/api/v1/dashboard/stats")
            assert unauth.status_code == 401

            headers = {"Authorization": "Bearer " + issue_access(actor, sid)}
            ok = await client.get("/api/v1/dashboard/stats", headers=headers)
            assert ok.status_code == 200
            payload = ok.json()
            assert payload["success"] is True
            data = payload["data"]
            assert data["timezone"] == "Asia/Ho_Chi_Minh"
            assert data["new_conversations_today"] == 3
            assert data["needs_seller"] == 1
            assert data["unprocessed_conversations"] == 4
            assert data["pending_orders"] == 2
            assert data["low_stock_variants"] == 5

            db.scalar.side_effect = OperationalError("SELECT 1", {}, Exception("down"))
            down = await client.get("/api/v1/dashboard/stats", headers=headers)
            assert down.status_code == 503
    finally:
        service.app.dependency_overrides.clear()
        sys.modules.pop("dashboard_service_main", None)
        await redis.aclose()
