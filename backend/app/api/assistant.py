import json
import uuid

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.deps import get_current_org_id, get_current_user
from app.logging_setup import get_logger
from app.models import User
from app.rate_limit import limiter, user_or_ip_key
from app.services.ai_assistant import chat, chat_stream
from app.services.ai_context import workspace_facts
from app.services.ai_credits import ensure_credits

router = APIRouter(prefix="/api/assistant", tags=["assistant"])
settings = get_settings()
log = get_logger(__name__)


class ChatMessage(BaseModel):
    role: str  # "user" | "assistant"
    content: str


class AssistantRequest(BaseModel):
    message: str
    locale: str = "en"
    history: list[ChatMessage] = []


class AssistantResponse(BaseModel):
    reply: str


@router.post("/chat", response_model=AssistantResponse)
@limiter.limit(f"{settings.rate_limit_assistant_per_minute}/minute", key_func=user_or_ip_key)
async def chat_with_assistant(
    request: Request,
    payload: AssistantRequest,
    user: User = Depends(get_current_user),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
) -> AssistantResponse:
    await ensure_credits(db, org_id)
    prior = [{"role": m.role, "content": m.content} for m in payload.history]
    facts = await workspace_facts(db, org_id)
    reply = await chat(
        payload.message, locale=payload.locale or user.locale, history=prior, facts=facts
    )
    return AssistantResponse(reply=reply)


@router.post("/chat/stream")
@limiter.limit(f"{settings.rate_limit_assistant_per_minute}/minute", key_func=user_or_ip_key)
async def chat_stream_endpoint(
    request: Request,
    payload: AssistantRequest,
    user: User = Depends(get_current_user),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """SSE streaming endpoint — yields `data: {"token": "..."}` lines.
    Ends with `data: [DONE]`. Errors are sent as `data: {"error": "..."}` then DONE."""
    # Gate before opening the stream so an exhausted quota surfaces as a normal
    # 402, not a mid-stream error token.
    await ensure_credits(db, org_id)
    prior = [{"role": m.role, "content": m.content} for m in payload.history]
    facts = await workspace_facts(db, org_id)

    async def generate():
        try:
            async for chunk in chat_stream(
                payload.message,
                locale=payload.locale or user.locale,
                history=prior,
                facts=facts,
            ):
                yield f"data: {json.dumps({'token': chunk})}\n\n"
        except Exception:
            log.warning("assistant.stream_failed", exc_info=True)
            yield f"data: {json.dumps({'error': 'assistant_failed'})}\n\n"
        finally:
            yield "data: [DONE]\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")
