"""Persist AI jobs, action idempotency and seller-takeover fences."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.mysql import DATETIME

revision = "0008_ai_workflow"
down_revision = "0007_platform_delivery"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("conversations", sa.Column("ai_context_expires_at", DATETIME(fsp=6), nullable=True))

    op.create_table(
        "ai_actions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("incoming_message_id", sa.String(36), sa.ForeignKey("messages.id"), nullable=False),
        sa.Column("conversation_id", sa.String(36), sa.ForeignKey("conversations.id"), nullable=False),
        sa.Column("expected_generation", sa.Integer(), nullable=False),
        sa.Column("reply_message_id", sa.String(36), sa.ForeignKey("messages.id"), nullable=True),
        sa.Column("order_id", sa.String(36), sa.ForeignKey("orders.id"), nullable=True),
        sa.Column("state", sa.Enum("HANDOFF", "REPLY_QUEUED", "SENT", "FAILED", name="ai_action_state_enum"), nullable=False),
        sa.Column("handoff_reason", sa.String(500), nullable=True),
        sa.Column("created_at", DATETIME(fsp=6), nullable=False),
        sa.Column("updated_at", DATETIME(fsp=6), nullable=False),
        sa.CheckConstraint("expected_generation >= 0", name="ck_ai_action_generation_nonneg"),
        sa.UniqueConstraint("incoming_message_id", name="uq_ai_action_incoming_message"),
        sa.UniqueConstraint("reply_message_id", name="uq_ai_action_reply_message"),
        mysql_engine="InnoDB",
    )
    op.create_index("ix_ai_action_conversation", "ai_actions", ["conversation_id", "created_at"])

    op.create_table(
        "ai_jobs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("conversation_id", sa.String(36), sa.ForeignKey("conversations.id"), nullable=False),
        sa.Column("incoming_message_id", sa.String(36), sa.ForeignKey("messages.id"), nullable=False),
        sa.Column("expected_generation", sa.Integer(), nullable=False),
        sa.Column("received_at", DATETIME(fsp=6), nullable=False),
        sa.Column("status", sa.Enum("PENDING", "PROCESSING", "ORDER_CREATED", "REPLY_QUEUED", "DONE", "HANDOFF", "CANCELLED",
                                     name="ai_job_status_enum"), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("lease_until", DATETIME(fsp=6), nullable=True),
        sa.Column("result", sa.JSON(), nullable=True),
        sa.Column("order_id", sa.String(36), sa.ForeignKey("orders.id"), nullable=True),
        sa.Column("reply_message_id", sa.String(36), sa.ForeignKey("messages.id"), nullable=True),
        sa.Column("error_code", sa.String(100), nullable=True),
        sa.Column("created_at", DATETIME(fsp=6), nullable=False),
        sa.Column("updated_at", DATETIME(fsp=6), nullable=False),
        sa.CheckConstraint("expected_generation >= 0", name="ck_ai_job_generation_nonneg"),
        sa.CheckConstraint("attempt_count >= 0", name="ck_ai_job_attempts_nonneg"),
        sa.UniqueConstraint("incoming_message_id", name="uq_ai_job_incoming_message"),
        mysql_engine="InnoDB",
    )
    op.create_index("ix_ai_job_due", "ai_jobs", ["status", "lease_until", "received_at"])
    op.create_index("ix_ai_job_conversation", "ai_jobs", ["conversation_id", "expected_generation"])

    op.add_column("conversation_outbox", sa.Column("ai_generation", sa.Integer(), nullable=True))
    op.add_column("conversation_outbox", sa.Column("ai_action_id", sa.String(36), nullable=True))
    op.create_foreign_key("fk_conversation_outbox_ai_action", "conversation_outbox", "ai_actions",
                          ["ai_action_id"], ["id"])


def downgrade():
    op.drop_constraint("fk_conversation_outbox_ai_action", "conversation_outbox", type_="foreignkey")
    op.drop_column("conversation_outbox", "ai_action_id")
    op.drop_column("conversation_outbox", "ai_generation")
    op.drop_index("ix_ai_job_conversation", table_name="ai_jobs")
    op.drop_index("ix_ai_job_due", table_name="ai_jobs")
    op.drop_table("ai_jobs")
    op.drop_index("ix_ai_action_conversation", table_name="ai_actions")
    op.drop_table("ai_actions")
    op.drop_column("conversations", "ai_context_expires_at")
