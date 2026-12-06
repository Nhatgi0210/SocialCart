"""Dashboard service: read-only aggregation theo ngay Viet Nam."""
from datetime import datetime, timedelta, timezone

from fastapi import Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.db.models import Conversation, Order, Product, Variant
from shared.inbox_http import DB, inbox_service, success

VN_TZ = timezone(timedelta(hours=7))

app, seller = inbox_service("dashboard-service")


def vietnam_day_bounds(now_utc: datetime | None = None) -> tuple[str, datetime, datetime]:
    """Return (YYYY-MM-DD in Asia/Ho_Chi_Minh, start_utc_naive, end_utc_naive)."""
    current = now_utc or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    local_now = current.astimezone(VN_TZ)
    vn_midnight = datetime(local_now.year, local_now.month, local_now.day, tzinfo=VN_TZ)
    start_utc = vn_midnight.astimezone(timezone.utc).replace(tzinfo=None)
    end_utc = start_utc + timedelta(days=1)
    return local_now.strftime("%Y-%m-%d"), start_utc, end_utc


async def compute_stats(db: AsyncSession, now_utc: datetime | None = None) -> dict:
    """Aggregate read-only seller metrics from MySQL."""
    vn_date, start_utc, end_utc = vietnam_day_bounds(now_utc)
    new_conversations_today = await db.scalar(
        select(func.count()).select_from(Conversation).where(
            Conversation.created_at >= start_utc,
            Conversation.created_at < end_utc,
        )
    )
    needs_seller = await db.scalar(
        select(func.count()).select_from(Conversation).where(Conversation.ai_status == "NEEDS_SELLER")
    )
    unprocessed_conversations = await db.scalar(
        select(func.count()).select_from(Conversation).where(Conversation.status.in_(("NEW", "IN_PROGRESS")))
    )
    pending_orders = await db.scalar(
        select(func.count()).select_from(Order).where(Order.status == "PENDING")
    )
    low_stock_variants = await db.scalar(
        select(func.count())
        .select_from(Variant)
        .join(Product, Variant.product_id == Product.id)
        .where(
            Variant.deleted_at.is_(None),
            Product.deleted_at.is_(None),
            Variant.stock <= Variant.low_stock_threshold,
        )
    )
    return {
        "date": vn_date,
        "timezone": "Asia/Ho_Chi_Minh",
        "new_conversations_today": int(new_conversations_today or 0),
        "needs_seller": int(needs_seller or 0),
        "unprocessed_conversations": int(unprocessed_conversations or 0),
        "pending_orders": int(pending_orders or 0),
        "low_stock_variants": int(low_stock_variants or 0),
    }


@app.get("/api/v1/dashboard/stats", dependencies=[Depends(seller)])
async def get_dashboard_stats(db: DB):
    return success(await compute_stats(db))
