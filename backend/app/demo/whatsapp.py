"""WhatsApp inside a demo: a message is stored as delivered and the customer
answers, but nothing is queued and nothing leaves the server."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.demo.texts import texts_for
from app.models import (
    Conversation,
    Message,
    MessageDirection,
    MessageStatus,
    MessageType,
    User,
)


def _wamid() -> str:
    return f"demo.{uuid.uuid4().hex}"


async def deliver(db: AsyncSession, conv: Conversation, msg: Message, user: User) -> None:
    """Mark `msg` delivered and store the customer's answer. Commits."""
    msg.wa_message_id = _wamid()
    msg.status = MessageStatus.delivered
    if msg.type is not MessageType.reaction:
        sent = await db.scalar(
            select(func.count())
            .select_from(Message)
            .where(
                Message.conversation_id == conv.id,
                Message.direction == MessageDirection.outbound,
            )
        )
        replies = texts_for(user.locale).replies
        body = replies[(sent or 0) % len(replies)]
        at = datetime.now(UTC) + timedelta(seconds=1)
        db.add(
            Message(
                organization_id=conv.organization_id,
                conversation_id=conv.id,
                wa_message_id=_wamid(),
                direction=MessageDirection.inbound,
                type=MessageType.text,
                body=body,
                status=MessageStatus.received,
                timestamp=at,
            )
        )
        conv.last_message_at = conv.last_inbound_at = at
        conv.last_message_preview = body
    await db.commit()
    await db.refresh(msg)


def templates(locale: str) -> list[dict]:
    return [
        {
            "name": name,
            "language": "de" if locale == "rm" else locale,
            "status": "APPROVED",
            "category": category,
            "body_text": body,
            "variable_count": body.count("{{"),
        }
        for name, category, body in texts_for(locale).whatsapp_templates
    ]


def profile(locale: str) -> dict:
    return {
        "about": texts_for(locale).about,
        "email": "hello@atelier-nord.example",
        "vertical": "RETAIL",
        "websites": ["https://atelier-nord.example"],
    }
