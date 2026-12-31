import json
import uuid
from typing import Any, Literal

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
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
from app.services.llm import is_configured
from app.services.llm_usage import persist_usage

router = APIRouter(prefix="/api/assistant", tags=["assistant"])
settings = get_settings()
log = get_logger(__name__)


MAX_CHARS = 4000
MAX_TURNS = 12


class ChatMessage(BaseModel):
    # Only these two: a "system" turn from the browser would rewrite the rules.
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=MAX_CHARS)


class AssistantRequest(BaseModel):
    message: str = Field(min_length=1, max_length=MAX_CHARS)
    locale: str = Field(default="en", max_length=8)
    history: list[ChatMessage] = Field(default_factory=list, max_length=MAX_TURNS)


async def _prepare(
    db: AsyncSession, org_id: uuid.UUID, user: User, payload: AssistantRequest
) -> dict[str, Any]:
    """Check the allowance, count the action and gather what `chat` needs."""
    allowed = await ensure_credits(db, org_id, user)
    if allowed and is_configured():
        await persist_usage(
            db,
            organization_id=org_id,
            use_case="assistant",
            records=[{"provider": settings.llm_provider, "model": ""}],
            user_id=user.id,
        )
    return {
        "user_message": payload.message,
        "locale": payload.locale or user.locale,
        "history": [m.model_dump() for m in payload.history],
        "facts": await workspace_facts(db, org_id),
        "allowed": allowed,
    }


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
    reply = await chat(**await _prepare(db, org_id, user, payload))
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
    question = await _prepare(db, org_id, user, payload)

    async def generate():
        try:
            async for chunk in chat_stream(**question):
                yield f"data: {json.dumps({'token': chunk})}\n\n"
        except Exception:
            log.warning("assistant.stream_failed", exc_info=True)
            yield f"data: {json.dumps({'error': 'assistant_failed'})}\n\n"
        finally:
            yield "data: [DONE]\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")
