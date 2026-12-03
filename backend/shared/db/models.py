"""
ORM models tập trung cho toàn bộ SocialCart V1.

Quy ước:
- ID: UUID chuỗi 36 ký tự, default=uuid4
- Tiền: Integer VNĐ (không DECIMAL/FLOAT)
- Timestamp: DATETIME(6) UTC, không timezone-aware type
- Xóa mềm: deleted_at nullable
- version: tăng khi cần optimistic lock
- Không tạo bảng qua create_all; dùng Alembic migration
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Enum,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.mysql import DATETIME, MEDIUMTEXT
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    from datetime import timezone
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


# ─────────────────────────── AUTH ────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, onupdate=_now, nullable=False)

    __table_args__ = (
        Index("ix_users_email", "email"),
        {"mysql_engine": "InnoDB"},
    )


# ─────────────────────────── PLATFORM ────────────────────────────────────────

class PlatformConnection(Base):
    __tablename__ = "platform_connections"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    platform: Mapped[str] = mapped_column(Enum("FACEBOOK", "ZALO", name="platform_enum"), nullable=False)
    account_id: Mapped[str] = mapped_column(String(255), nullable=False)  # Page ID / OA ID
    display_name: Mapped[str | None] = mapped_column(String(255))
    # Token mã hóa AES-256-GCM, không trả về UI
    encrypted_access_token: Mapped[str | None] = mapped_column(Text)
    encrypted_refresh_token: Mapped[str | None] = mapped_column(Text)
    token_expires_at: Mapped[datetime | None] = mapped_column(DATETIME(fsp=6))
    last_error_code: Mapped[str | None] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(
        Enum("CONNECTED", "DISCONNECTED", "ERROR", name="connection_status_enum"),
        default="DISCONNECTED",
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, onupdate=_now, nullable=False)

    __table_args__ = (
        UniqueConstraint("platform", name="uq_platform_single"),
        UniqueConstraint("platform", "account_id", name="uq_platform_connection_account"),
        {"mysql_engine": "InnoDB"},
    )


# ─────────────────────────── CUSTOMER ────────────────────────────────────────

class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    platform: Mapped[str] = mapped_column(Enum("FACEBOOK", "ZALO", name="platform_enum2"), nullable=False)
    platform_account_id: Mapped[str] = mapped_column(String(255), nullable=False)  # Page/OA ID
    platform_user_id: Mapped[str] = mapped_column(String(255), nullable=False)
    display_name: Mapped[str | None] = mapped_column(String(100))
    avatar_url: Mapped[str | None] = mapped_column(String(1000))
    phone: Mapped[str | None] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, onupdate=_now, nullable=False)

    notes: Mapped[list[CustomerNote]] = relationship("CustomerNote", back_populates="customer", lazy="select")

    __table_args__ = (
        UniqueConstraint("platform", "platform_account_id", "platform_user_id", name="uq_customer_platform"),
        Index("ix_customer_platform_user", "platform", "platform_account_id", "platform_user_id"),
        {"mysql_engine": "InnoDB"},
    )


class CustomerNote(Base):
    __tablename__ = "customer_notes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    customer_id: Mapped[str] = mapped_column(String(36), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, onupdate=_now, nullable=False)

    customer: Mapped[Customer] = relationship("Customer", back_populates="notes")

    __table_args__ = (
        Index("ix_customer_notes_customer_id", "customer_id"),
        {"mysql_engine": "InnoDB"},
    )


# ─────────────────────────── CONVERSATION ────────────────────────────────────

class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    platform: Mapped[str] = mapped_column(Enum("FACEBOOK", "ZALO", name="platform_enum3"), nullable=False)
    platform_account_id: Mapped[str] = mapped_column(String(255), nullable=False)
    platform_chat_id: Mapped[str] = mapped_column(String(255), nullable=False)
    customer_id: Mapped[str] = mapped_column(String(36), ForeignKey("customers.id"), nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("NEW", "IN_PROGRESS", "RESOLVED", name="conv_status_enum"),
        default="NEW", nullable=False,
    )
    ai_status: Mapped[str] = mapped_column(
        Enum("AI_HANDLING", "NEEDS_SELLER", "SELLER_HANDLING", name="conv_ai_status_enum"),
        default="AI_HANDLING", nullable=False,
    )
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    ai_context: Mapped[dict | None] = mapped_column(JSON)
    ai_context_expires_at: Mapped[datetime | None] = mapped_column(DATETIME(fsp=6))
    ai_generation: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_message_at: Mapped[datetime | None] = mapped_column(DATETIME(fsp=6))
    created_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, onupdate=_now, nullable=False)

    messages: Mapped[list[Message]] = relationship("Message", back_populates="conversation", lazy="select")

    __table_args__ = (
        UniqueConstraint("platform", "platform_account_id", "platform_chat_id", name="uq_conversation_platform"),
        UniqueConstraint("id", "customer_id", name="uq_conversation_customer"),
        CheckConstraint("version >= 1", name="ck_conversation_version_min"),
        CheckConstraint("ai_generation >= 0", name="ck_conversation_ai_generation_min"),
        Index("ix_conversation_customer_id", "customer_id"),
        Index("ix_conversation_last_message_at", "last_message_at"),
        {"mysql_engine": "InnoDB"},
    )


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    conversation_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False
    )
    platform: Mapped[str] = mapped_column(Enum("FACEBOOK", "ZALO", name="platform_enum4"), nullable=False)
    platform_account_id: Mapped[str] = mapped_column(String(255), nullable=False)
    platform_msg_id: Mapped[str | None] = mapped_column(String(255))  # nullable cho message SELLER/AI outgoing
    sender: Mapped[str] = mapped_column(
        Enum("CUSTOMER", "SELLER", "AI", name="msg_sender_enum"),
        nullable=False,
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("SENDING", "SENT", "FAILED", name="msg_status_enum"),
        default="SENT", nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, onupdate=_now, nullable=False)

    error_code: Mapped[str | None] = mapped_column(String(100))
    delivery_unknown: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0", nullable=False)

    conversation: Mapped[Conversation] = relationship("Conversation", back_populates="messages")

    __table_args__ = (
        # Chống duplicate incoming message
        UniqueConstraint(
            "platform", "platform_account_id", "platform_msg_id",
            name="uq_message_platform_msg_id",
        ),
        CheckConstraint("length(content) >= 1", name="ck_message_content_nonempty"),
        Index("ix_message_conversation_id", "conversation_id"),
        Index("ix_message_created_at", "created_at"),
        {"mysql_engine": "InnoDB"},
    )


class RealtimeOutbox(Base):
    """Invalidations committed atomically with their owning service's mutation."""
    __tablename__ = "realtime_outbox"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    data: Mapped[dict] = mapped_column(JSON, nullable=False)
    attempt_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    next_attempt_at: Mapped[datetime | None] = mapped_column(DATETIME(fsp=6))
    created_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, nullable=False)
    sent_at: Mapped[datetime | None] = mapped_column(DATETIME(fsp=6))

    __table_args__ = (
        Index("ix_realtime_outbox_pending", "sent_at", "next_attempt_at", "created_at"),
        CheckConstraint("attempt_count >= 0", name="ck_realtime_attempts_nonneg"),
        {"mysql_engine": "InnoDB"},
    )


class ConversationOutbox(Base):
    """Outbox bền vững cho outgoing message; worker dispatch đến platform."""
    __tablename__ = "conversation_outbox"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    conversation_id: Mapped[str] = mapped_column(String(36), ForeignKey("conversations.id"), nullable=False)
    message_id: Mapped[str] = mapped_column(String(36), ForeignKey("messages.id"), nullable=False, unique=True)
    status: Mapped[str] = mapped_column(
        Enum("PENDING", "SENT", "FAILED", name="outbox_status_enum"),
        default="PENDING", nullable=False,
    )
    attempt_count: Mapped[int] = mapped_column(SmallInteger, default=0, nullable=False)
    next_attempt_at: Mapped[datetime | None] = mapped_column(DATETIME(fsp=6))
    ai_generation: Mapped[int | None] = mapped_column(Integer)
    ai_action_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("ai_actions.id"))
    created_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, onupdate=_now, nullable=False)

    __table_args__ = (
        Index("ix_outbox_status_next_attempt", "status", "next_attempt_at"),
        {"mysql_engine": "InnoDB"},
    )


# ─────────────────────────── PRODUCT ─────────────────────────────────────────

class Product(Base):
    __tablename__ = "products"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    image_url: Mapped[str | None] = mapped_column(String(1000))
    status: Mapped[str] = mapped_column(
        Enum("ACTIVE", "INACTIVE", name="product_status_enum"),
        default="ACTIVE", nullable=False,
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DATETIME(fsp=6))
    created_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, onupdate=_now, nullable=False)

    variants: Mapped[list[Variant]] = relationship("Variant", back_populates="product", lazy="select")

    __table_args__ = (
        Index("ix_product_status_deleted", "status", "deleted_at"),
        {"mysql_engine": "InnoDB"},
    )


class Variant(Base):
    __tablename__ = "variants"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    price: Mapped[int] = mapped_column(Integer, nullable=False)       # VNĐ nguyên
    low_stock_threshold: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    stock: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DATETIME(fsp=6))
    created_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, onupdate=_now, nullable=False)

    product: Mapped[Product] = relationship("Product", back_populates="variants")

    __table_args__ = (
        CheckConstraint("price >= 1 AND price <= 2147483647", name="ck_variant_price_range"),
        CheckConstraint("low_stock_threshold >= 0", name="ck_variant_threshold_nonneg"),
        CheckConstraint("stock >= 0", name="ck_variant_stock_nonneg"),
        CheckConstraint("version >= 1", name="ck_variant_version_min"),
        Index("ix_variant_product_id", "product_id"),
        {"mysql_engine": "InnoDB"},
    )


# ─────────────────────────── ORDER ───────────────────────────────────────────

class Order(Base):
    __tablename__ = "orders"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    order_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    customer_id: Mapped[str] = mapped_column(String(36), ForeignKey("customers.id"), nullable=False)
    conversation_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("conversations.id"))
    status: Mapped[str] = mapped_column(
        Enum("PENDING", "CONFIRMED", "SHIPPING", "COMPLETED", "CANCELLED", name="order_status_enum"),
        default="PENDING", nullable=False,
    )
    total_amount: Mapped[int] = mapped_column(Integer, nullable=False)  # VNĐ
    shipping_name: Mapped[str | None] = mapped_column(String(100))
    shipping_phone: Mapped[str | None] = mapped_column(String(20))
    shipping_address: Mapped[str | None] = mapped_column(String(500))
    note: Mapped[str | None] = mapped_column(Text)
    created_by: Mapped[str] = mapped_column(Enum("AI", "SELLER", name="order_creator_enum"), nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, onupdate=_now, nullable=False)

    items: Mapped[list[OrderItem]] = relationship("OrderItem", back_populates="order", lazy="select")

    __table_args__ = (
        CheckConstraint("total_amount >= 1", name="ck_order_total_nonneg"),
        ForeignKeyConstraint(["conversation_id", "customer_id"], ["conversations.id", "conversations.customer_id"], name="fk_order_conversation_customer"),
        CheckConstraint("version >= 1", name="ck_order_version_min"),
        Index("ix_order_customer_id", "customer_id"),
        Index("ix_order_status", "status"),
        Index("ix_order_created_at", "created_at"),
        {"mysql_engine": "InnoDB"},
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    order_id: Mapped[str] = mapped_column(String(36), ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    variant_id: Mapped[str] = mapped_column(String(36), ForeignKey("variants.id"), nullable=False)
    # Snapshot tên/giá tại thời điểm tạo đơn
    product_name_snapshot: Mapped[str] = mapped_column(String(200), nullable=False)
    variant_name_snapshot: Mapped[str] = mapped_column(String(100), nullable=False)
    unit_price: Mapped[int] = mapped_column(Integer, nullable=False)   # VNĐ snapshot
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)

    order: Mapped[Order] = relationship("Order", back_populates="items")

    __table_args__ = (
        CheckConstraint("unit_price >= 1", name="ck_order_item_price_pos"),
        CheckConstraint("quantity >= 1 AND quantity <= 1000000", name="ck_order_item_qty_range"),
        Index("ix_order_item_order_id", "order_id"),
        {"mysql_engine": "InnoDB"},
    )


class InventoryMovement(Base):
    """Ledger ghi từng lần trừ/hoàn kho theo đơn hàng."""
    __tablename__ = "inventory_movements"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    order_id: Mapped[str] = mapped_column(String(36), ForeignKey("orders.id"), nullable=False)
    variant_id: Mapped[str] = mapped_column(String(36), ForeignKey("variants.id"), nullable=False)
    movement_type: Mapped[str] = mapped_column(
        Enum("DEDUCT", "RESTORE", name="movement_type_enum"), nullable=False
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, nullable=False)

    __table_args__ = (
        UniqueConstraint("order_id", "variant_id", "movement_type", name="uq_inventory_movement"),
        CheckConstraint("quantity >= 1", name="ck_inventory_qty_pos"),
        Index("ix_inventory_order_id", "order_id"),
        {"mysql_engine": "InnoDB"},
    )


class RequestIdempotency(Base):
    """Cache kết quả idempotent cho mutation API."""
    __tablename__ = "request_idempotency"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    actor_id: Mapped[str] = mapped_column(String(36), nullable=False)    # user_id / worker_id
    operation: Mapped[str] = mapped_column(String(100), nullable=False)  # e.g. "order.create"
    key: Mapped[str] = mapped_column(String(255), nullable=False)        # client-supplied key
    request_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_id: Mapped[str | None] = mapped_column(String(36))
    response_body: Mapped[str | None] = mapped_column(Text().with_variant(MEDIUMTEXT(), "mysql"))
    expires_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), nullable=False)  # TTL >= 24h
    created_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, nullable=False)

    __table_args__ = (
        UniqueConstraint("actor_id", "operation", "key", name="uq_idempotency_actor_op_key"),
        Index("ix_idempotency_expires_at", "expires_at"),
        {"mysql_engine": "InnoDB"},
    )


# ─────────────────────────── AI ──────────────────────────────────────────────

class AIFaq(Base):
    __tablename__ = "ai_faqs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    trigger_keywords: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    question: Mapped[str] = mapped_column(String(1000), nullable=False)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, onupdate=_now, nullable=False)


class AIConfig(Base):
    """Cấu hình AI: payment template, collection timeout, v.v."""
    __tablename__ = "ai_config"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    key: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, onupdate=_now, nullable=False)

    __table_args__ = (
        Index("ix_ai_config_key", "key"),
        {"mysql_engine": "InnoDB"},
    )


class AIAction(Base):
    """Conversation-owned idempotent AI reply/handoff and dispatch fence."""
    __tablename__ = "ai_actions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    incoming_message_id: Mapped[str] = mapped_column(String(36), ForeignKey("messages.id"), nullable=False, unique=True)
    conversation_id: Mapped[str] = mapped_column(String(36), ForeignKey("conversations.id"), nullable=False)
    expected_generation: Mapped[int] = mapped_column(Integer, nullable=False)
    reply_message_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("messages.id"), unique=True)
    order_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("orders.id"))
    state: Mapped[str] = mapped_column(
        Enum("HANDOFF", "REPLY_QUEUED", "SENT", "FAILED", name="ai_action_state_enum"), nullable=False
    )
    handoff_reason: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, onupdate=_now, nullable=False)

    __table_args__ = (
        CheckConstraint("expected_generation >= 0", name="ck_ai_action_generation_nonneg"),
        Index("ix_ai_action_conversation", "conversation_id", "created_at"),
        {"mysql_engine": "InnoDB"},
    )


class AIJob(Base):
    """Durable incoming-message work; retryable without repeating order/reply side effects."""
    __tablename__ = "ai_jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    conversation_id: Mapped[str] = mapped_column(String(36), ForeignKey("conversations.id"), nullable=False)
    incoming_message_id: Mapped[str] = mapped_column(String(36), ForeignKey("messages.id"), nullable=False, unique=True)
    expected_generation: Mapped[int] = mapped_column(Integer, nullable=False)
    received_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("PENDING", "PROCESSING", "ORDER_CREATED", "REPLY_QUEUED", "DONE", "HANDOFF", "CANCELLED",
             name="ai_job_status_enum"), default="PENDING", nullable=False
    )
    attempt_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    lease_until: Mapped[datetime | None] = mapped_column(DATETIME(fsp=6))
    result: Mapped[dict | None] = mapped_column(JSON)
    order_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("orders.id"))
    reply_message_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("messages.id"))
    error_code: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, onupdate=_now, nullable=False)

    __table_args__ = (
        CheckConstraint("expected_generation >= 0", name="ck_ai_job_generation_nonneg"),
        CheckConstraint("attempt_count >= 0", name="ck_ai_job_attempts_nonneg"),
        Index("ix_ai_job_due", "status", "lease_until", "received_at"),
        Index("ix_ai_job_conversation", "conversation_id", "expected_generation"),
        {"mysql_engine": "InnoDB"},
    )


# ─────────────────────────── WEBHOOK ─────────────────────────────────────────

class WebhookReceipt(Base):
    """Bền vững receipt webhook, dùng để dedup incoming event."""
    __tablename__ = "webhook_receipts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    platform: Mapped[str] = mapped_column(Enum("FACEBOOK", "ZALO", name="platform_enum5"), nullable=False)
    account_id: Mapped[str] = mapped_column(String(255), nullable=False)
    event_id: Mapped[str] = mapped_column(String(255), nullable=False)
    raw_payload: Mapped[str] = mapped_column(Text().with_variant(MEDIUMTEXT(), "mysql"), nullable=False)
    processed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, nullable=False)

    __table_args__ = (
        UniqueConstraint("platform", "account_id", "event_id", name="uq_webhook_receipt"),
        Index("ix_webhook_receipt_processed", "processed", "created_at"),
        {"mysql_engine": "InnoDB"},
    )


class WebhookOutbox(Base):
    """Durable work created after receiving a verified provider event."""
    __tablename__ = "webhook_outbox"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    receipt_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("webhook_receipts.id"), unique=True)
    platform: Mapped[str] = mapped_column(Enum("FACEBOOK", "ZALO", name="platform_enum6"), nullable=False)
    payload: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("PENDING", "SENT", "FAILED", name="webhook_outbox_status_enum"),
        default="PENDING", nullable=False,
    )
    attempt_count: Mapped[int] = mapped_column(SmallInteger, default=0, nullable=False)
    next_attempt_at: Mapped[datetime | None] = mapped_column(DATETIME(fsp=6))
    created_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, onupdate=_now, nullable=False)

    __table_args__ = (
        Index("ix_webhook_outbox_status_next", "status", "next_attempt_at"),
        {"mysql_engine": "InnoDB"},
    )


class PlatformDispatch(Base):
    """Persist the point beyond which a provider request may have been sent."""
    __tablename__ = "platform_dispatches"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    message_id: Mapped[str] = mapped_column(String(36), nullable=False)
    request_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    result: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=_now, nullable=False)
