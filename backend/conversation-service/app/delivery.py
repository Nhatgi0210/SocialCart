from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx
from sqlalchemy import or_, select

from shared.config import settings
from shared.db.models import AIAction, Conversation, ConversationOutbox, Message, RealtimeOutbox
from shared.db.session import get_session_factory
from shared.service_http import internal_request, poll
from shared.auth import AuthError


def message_data(row):
    return {"id": row.id, "conversation_id": row.conversation_id, "sender": row.sender, "content": row.content,
            "status": row.status, "platform_msg_id": row.platform_msg_id, "error_code": row.error_code,
            "delivery_unknown": row.delivery_unknown, "created_at": row.created_at.isoformat() + "Z"}


def changed(db, row):
    db.add(RealtimeOutbox(event_type="message:updated", data={
        "conversation_id": row.conversation_id, "message_id": row.id, "status": row.status,
    }))


async def handoff_failed_ai_delivery(db, action, reason):
    if action is None:
        return
    action.state, action.handoff_reason = "FAILED", reason
    conversation = await db.scalar(select(Conversation).where(Conversation.id == action.conversation_id).with_for_update())
    if (conversation is not None and conversation.ai_status == "AI_HANDLING"
            and conversation.ai_generation == action.expected_generation):
        conversation.ai_status = "NEEDS_SELLER"
        conversation.ai_generation += 1
        conversation.version += 1
        db.add(RealtimeOutbox(event_type="conversation:updated", data={
            "conversation_id": conversation.id, "version": conversation.version,
        }))


async def dispatch_one():
    factory = get_session_factory()
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    async with factory.begin() as db:
        job = await db.scalar(select(ConversationOutbox).where(ConversationOutbox.status == "PENDING",
            or_(ConversationOutbox.next_attempt_at.is_(None), ConversationOutbox.next_attempt_at <= now))
            .order_by(ConversationOutbox.created_at, ConversationOutbox.id).limit(1).with_for_update(skip_locked=True))
        if job is None:
            return False
        row = await db.get(Message, job.message_id, with_for_update=True)
        action = await db.get(AIAction, job.ai_action_id, with_for_update=True) if job.ai_action_id else None
        if action is not None:
            conversation = await db.scalar(select(Conversation).where(
                Conversation.id == action.conversation_id).with_for_update())
            if (action.state != "REPLY_QUEUED" or conversation is None
                    or conversation.ai_status != "AI_HANDLING"
                    or conversation.ai_generation != job.ai_generation
                    or action.expected_generation != job.ai_generation):
                row.status, row.error_code, row.delivery_unknown = "FAILED", "AI_REVOKED", False
                job.status = "FAILED"
                action.state, action.handoff_reason = "FAILED", "AI_REVOKED"
                changed(db, row)
                return True
        if row.delivery_unknown:
            row.status, row.error_code = "FAILED", "DELIVERY_UNKNOWN"
            job.status = "FAILED"
            await handoff_failed_ai_delivery(db, action, "DELIVERY_UNKNOWN")
            changed(db, row)
            return True
        if row.status != "SENDING":
            job.status = "SENT" if row.status == "SENT" else "FAILED"
            return True
        row.delivery_unknown = True
        row.error_code = "DISPATCH_IN_PROGRESS"
        job.attempt_count += 1
        job.next_attempt_at = now + timedelta(seconds=60)
        message_id, job_id = row.id, job.id
        attempt_id = str(uuid4())
    # The durable unknown marker prevents blind resend after worker/network crashes.
    try:
        result = await internal_request("POST", settings.platform_service_url + f"/internal/messages/{message_id}/dispatch",
                                        body={"attempt_id": attempt_id})
    except (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout):
        result = {"accepted": False, "delivery_unknown": False, "error_code": "CONNECTION_FAILED"}
    except AuthError as exc:
        result = {"accepted": False, "delivery_unknown": exc.code != "CONFIG_REQUIRED", "error_code": exc.code}
    except httpx.HTTPError:
        result = {"accepted": False, "delivery_unknown": True, "error_code": "DELIVERY_UNKNOWN"}
    async with factory.begin() as db:
        job = await db.get(ConversationOutbox, job_id, with_for_update=True)
        row = await db.get(Message, message_id, with_for_update=True)
        row.delivery_unknown = bool(result.get("delivery_unknown", False))
        row.error_code = result.get("error_code")
        if result.get("accepted") and result.get("provider_message_id"):
            row.status, row.error_code, row.delivery_unknown = "SENT", None, False
            row.platform_msg_id = result["provider_message_id"]
            job.status = "SENT"
            if job.ai_action_id:
                action = await db.get(AIAction, job.ai_action_id, with_for_update=True)
                if action is not None:
                    action.state = "SENT"
        elif row.error_code == "CONNECTION_FAILED" and job.attempt_count < 3:
            job.next_attempt_at = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(seconds=5 * job.attempt_count)
        else:
            row.status, job.status = "FAILED", "FAILED"
            if job.ai_action_id:
                action = await db.get(AIAction, job.ai_action_id, with_for_update=True)
                await handoff_failed_ai_delivery(db, action, row.error_code or "PROVIDER_REJECTED")
        changed(db, row)
    return True


async def outgoing_worker():
    await poll(dispatch_one)
