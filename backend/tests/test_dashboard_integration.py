"""Opt-in MySQL/Redis integration test for dashboard-service and product low-stock outbox."""
import asyncio
import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx
import pytest
from alembic import command
from alembic.config import Config
from redis.asyncio import Redis
from sqlalchemy import delete, select
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from shared.auth import Sessions, issue_access, session_key
from shared.config import settings
from shared.db.models import Conversation, Customer, Order, OrderItem, Product, RealtimeOutbox, Variant
from shared.db.session import get_session
from tests.conftest import BACKEND, load_service
from tests.test_auth import rsa_keys  # noqa: F401


@pytest.mark.asyncio
async def test_dashboard_stats_mysql_and_product_outbox(monkeypatch, rsa_keys):
    database, cache = os.getenv("SC_TEST_DATABASE_URL"), os.getenv("SC_TEST_REDIS_URL")
    if not database or not cache:
        pytest.skip("Requires isolated MySQL and Redis")
    assert (make_url(database).database or "").startswith("socialcart_test_")
    assert make_url(cache).database == "15"
    monkeypatch.setattr(settings, "database_url", database)
    await asyncio.to_thread(command.upgrade, Config(str(BACKEND / "shared/db/alembic.ini")), "head")

    engine = create_async_engine(database, pool_pre_ping=True)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    redis = Redis.from_url(cache, decode_responses=True)
    actor, sid = str(uuid4()), str(uuid4())
    await Sessions(redis).create(actor, sid)

    async def db_session():
        async with factory() as db:
            yield db

    monkeypatch.setattr(Redis, "from_url", lambda *_args, **_kwargs: redis)
    monkeypatch.setattr("shared.inbox_http.Redis.from_url", lambda *_args, **_kwargs: redis)
    dashboard = load_service("dashboard-service", fresh=True)
    product_svc = load_service("product-service", fresh=True)
    gateway = load_service("api-gateway", fresh=True)
    dashboard.app.dependency_overrides[get_session] = db_session
    product_svc.app.dependency_overrides[get_session] = db_session
    monkeypatch.setattr(dashboard.app.state, "redis", redis)
    monkeypatch.setattr(product_svc.app.state, "redis", redis)
    monkeypatch.setattr(gateway, "get_redis", lambda: redis)

    now_utc = datetime.now(timezone.utc)
    _, start_utc, _ = dashboard.vietnam_day_bounds(now_utc)
    inside_today = start_utc + timedelta(minutes=5)
    before_today = start_utc - timedelta(seconds=1)

    try:
        async with factory.begin() as db:
            customer = Customer(platform="FACEBOOK", platform_account_id="dash-test", platform_user_id=actor)
            active_prod = Product(name="Sản phẩm active", status="ACTIVE")
            deleted_prod = Product(name="Sản phẩm đã xóa", status="INACTIVE", deleted_at=now_utc.replace(tzinfo=None))
            db.add_all([customer, active_prod, deleted_prod])
            await db.flush()

            low_var = Variant(product_id=active_prod.id, name="Thấp", price=100000, stock=2, low_stock_threshold=2)
            ok_var = Variant(product_id=active_prod.id, name="Đủ", price=100000, stock=5, low_stock_threshold=2)
            deleted_var = Variant(
                product_id=active_prod.id,
                name="Đã xóa",
                price=100000,
                stock=0,
                low_stock_threshold=2,
                deleted_at=now_utc.replace(tzinfo=None),
            )
            deleted_prod_var = Variant(product_id=deleted_prod.id, name="Xóa theo sp", price=100000, stock=0, low_stock_threshold=2)
            conv_new_today = Conversation(
                platform="FACEBOOK",
                platform_account_id="dash-test",
                platform_chat_id="c1-" + actor,
                customer_id=customer.id,
                status="NEW",
                ai_status="NEEDS_SELLER",
                created_at=inside_today,
            )
            conv_in_progress_old = Conversation(
                platform="FACEBOOK",
                platform_account_id="dash-test",
                platform_chat_id="c2-" + actor,
                customer_id=customer.id,
                status="IN_PROGRESS",
                ai_status="SELLER_HANDLING",
                created_at=before_today,
            )
            conv_resolved_today = Conversation(
                platform="ZALO",
                platform_account_id="dash-test",
                platform_chat_id="c3-" + actor,
                customer_id=customer.id,
                status="RESOLVED",
                ai_status="AI_HANDLING",
                created_at=inside_today,
            )
            db.add_all([low_var, ok_var, deleted_var, deleted_prod_var, conv_new_today, conv_in_progress_old, conv_resolved_today])
            await db.flush()

            pending = Order(
                order_code="ORD-DASH-1-" + actor[:8],
                customer_id=customer.id,
                conversation_id=conv_new_today.id,
                status="PENDING",
                total_amount=100000,
                created_by="SELLER",
            )
            confirmed = Order(
                order_code="ORD-DASH-2-" + actor[:8],
                customer_id=customer.id,
                conversation_id=conv_in_progress_old.id,
                status="CONFIRMED",
                total_amount=100000,
                created_by="SELLER",
            )
            db.add_all([pending, confirmed])
            await db.flush()
            db.add(OrderItem(
                order_id=pending.id,
                variant_id=low_var.id,
                product_name_snapshot="Sản phẩm active",
                variant_name_snapshot="Thấp",
                unit_price=100000,
                quantity=1,
            ))

        http_client = httpx.AsyncClient
        monkeypatch.setattr(
            gateway.httpx,
            "AsyncClient",
            lambda **kwargs: http_client(
                transport=httpx.ASGITransport(
                    app=product_svc.app if "/api/v1/products" in str(kwargs) else dashboard.app
                ),
                **kwargs,
            ),
        )

        headers = {"Authorization": "Bearer " + issue_access(actor, sid)}
        async with http_client(transport=httpx.ASGITransport(app=dashboard.app), base_url="http://dashboard") as d_client:
            res = await d_client.get("/api/v1/dashboard/stats", headers=headers)
            assert res.status_code == 200
            stats = res.json()["data"]
            assert stats["timezone"] == "Asia/Ho_Chi_Minh"
            assert stats["new_conversations_today"] >= 2
            assert stats["needs_seller"] >= 1
            assert stats["unprocessed_conversations"] >= 2
            assert stats["pending_orders"] >= 1
            assert stats["low_stock_variants"] >= 1

        async with http_client(transport=httpx.ASGITransport(app=product_svc.app), base_url="http://products") as p_client:
            upd = await p_client.put(
                f"/api/v1/products/{active_prod.id}/variants/{ok_var.id}",
                headers=headers,
                json={"stock": 1, "expected_version": 1},
            )
            assert upd.status_code == 200

        async with factory() as db:
            outbox_rows = list(
                await db.scalars(
                    select(RealtimeOutbox).where(RealtimeOutbox.event_type == "dashboard:stats:updated")
                )
            )
            assert len(outbox_rows) >= 1
    finally:
        dashboard.app.dependency_overrides.clear()
        product_svc.app.dependency_overrides.clear()
        async with factory.begin() as db:
            await db.execute(delete(RealtimeOutbox))
            await db.execute(delete(OrderItem).where(OrderItem.order_id.in_([pending.id, confirmed.id])))
            await db.execute(delete(Order).where(Order.id.in_([pending.id, confirmed.id])))
            await db.execute(
                delete(Conversation).where(
                    Conversation.id.in_([conv_new_today.id, conv_in_progress_old.id, conv_resolved_today.id])
                )
            )
            await db.execute(
                delete(Variant).where(Variant.id.in_([low_var.id, ok_var.id, deleted_var.id, deleted_prod_var.id]))
            )
            await db.execute(delete(Product).where(Product.id.in_([active_prod.id, deleted_prod.id])))
            await db.execute(delete(Customer).where(Customer.id == customer.id))
        await redis.delete(session_key(sid))
        await redis.aclose()
        await engine.dispose()
