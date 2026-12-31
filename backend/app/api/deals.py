import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.activities import ENTITY_DEAL, ActivityType, record_activity
from app.api._concurrency import check_if_match
from app.api._documents import PDF_RESPONSES, pdf_response, queue_pdf
from app.api.dashboard import invalidate_dashboard_cache
from app.audit import record_audit
from app.custom_fields import validate_custom_fields
from app.database import get_db
from app.deps import ensure_can_mutate, get_current_org_id, get_current_user
from app.events import EventType, record_event
from app.logging_setup import get_logger
from app.models import Deal, DealStage, Organization, User
from app.pdf.context import deal_context
from app.rate_limit import limiter, user_or_ip_key
from app.schemas import DealCreate, DealOut, DealStageMove, DealUpdate, NextActionPayload

router = APIRouter(prefix="/api/deals", tags=["deals"])
log = get_logger(__name__)


def _check_if_match(deal: Deal, if_match: str | None) -> None:
    check_if_match(
        entity="deal",
        entity_id=deal.id,
        current_version=deal.version,
        if_match=if_match,
    )


async def _get_deal_or_404(db: AsyncSession, deal_id: uuid.UUID, org_id: uuid.UUID) -> Deal:
    result = await db.execute(
        select(Deal).where(Deal.id == deal_id, Deal.organization_id == org_id)
    )
    deal = result.scalar_one_or_none()
    if not deal or deal.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Deal not found")
    return deal


@router.post("/{deal_id}/pdf", status_code=status.HTTP_202_ACCEPTED)
async def generate_deal_pdf_endpoint(
    deal_id: uuid.UUID,
    user: User = Depends(get_current_user),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
):
    """Enqueue a deal-summary PDF (ADR-016) and return 202.

    The worker renders the document and attaches it to the deal, so the
    result shows up in `GET /api/attachments?entity_type=deal&...` and
    downloads via the existing presigned-URL endpoint. Idempotent within
    a 5-minute window — a double-click returns `{queued: false}`. On a server
    without a worker the answer carries `download_url`, the GET below.
    """
    deal = await _get_deal_or_404(db, deal_id, org_id)
    ensure_can_mutate(user, deal.owner_id)

    return await queue_pdf("deal", deal.id, org_id)


@router.get("/{deal_id}/pdf", response_class=Response, responses=PDF_RESPONSES)
@limiter.limit("30/minute", key_func=user_or_ip_key)
async def download_deal_pdf(
    request: Request,
    deal_id: uuid.UUID,
    locale: str | None = Query(default=None, max_length=5, description="defaults to the user's"),
    user: User = Depends(get_current_user),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
) -> Response:
    """Draw the deal as a PDF and return the file. Stores nothing and needs
    no worker, so it answers on every deployment."""
    deal = await _get_deal_or_404(db, deal_id, org_id)
    return await pdf_response("deal", await deal_context(db, deal), locale or user.locale)


@router.get("", response_model=list[DealOut])
async def list_deals(
    stage: DealStage | None = None,
    q: str | None = Query(default=None, description="search by title"),
    team_id: uuid.UUID | None = Query(default=None, description="filter by team_id"),
    customer_id: uuid.UUID | None = Query(default=None, description="filter by customer_id"),
    limit: int = Query(default=200, ge=1, le=500),
    _: User = Depends(get_current_user),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
) -> list[Deal]:
    stmt = (
        select(Deal)
        .where(Deal.organization_id == org_id)
        .order_by(Deal.stage, Deal.sort_index, Deal.created_at.desc(), Deal.id.desc())
        .limit(limit)
    )
    if stage:
        stmt = stmt.where(Deal.stage == stage)
    if q:
        stmt = stmt.where(Deal.title.ilike(f"%{q}%"))
    if team_id is not None:
        stmt = stmt.where(Deal.team_id == team_id)
    if customer_id is not None:
        stmt = stmt.where(Deal.customer_id == customer_id)
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.post("", response_model=DealOut, status_code=status.HTTP_201_CREATED)
async def create_deal(
    payload: DealCreate,
    user: User = Depends(get_current_user),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
) -> Deal:
    data = payload.model_dump()
    data["owner_id"] = data.get("owner_id") or user.id
    data["custom_fields"] = await validate_custom_fields(
        db, org_id, "deal", data.get("custom_fields"), partial=False
    )
    # Org default currency (plan.md §6) — only when the payload OMITS
    # the field (model_fields_set distinguishes omitted from the schema
    # default); an explicitly sent currency always wins.
    if "currency" not in payload.model_fields_set:
        org = await db.get(Organization, org_id)
        if org is not None:
            data["currency"] = org.default_currency

    # Sort index is org-scoped: a new deal lands at the bottom of its
    # column inside THIS org. Without the org filter we'd peek at every
    # tenant's pipeline order.
    max_index = (
        await db.execute(
            select(Deal.sort_index)
            .where(
                Deal.organization_id == org_id,
                Deal.stage == data["stage"],
            )
            .order_by(Deal.sort_index.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    data["sort_index"] = (max_index or 0) + 1

    deal = Deal(**data, organization_id=org_id)
    db.add(deal)
    await db.flush()
    await record_audit(
        db,
        actor=user,
        action="deal.create",
        entity_type="deal",
        entity_id=deal.id,
        organization_id=org_id,
        metadata={"stage": deal.stage.value, "value": deal.value},
    )
    await record_activity(
        db,
        entity_type=ENTITY_DEAL,
        entity_id=deal.id,
        activity_type=ActivityType.created,
        organization_id=org_id,
        actor=user,
        metadata={"stage": deal.stage.value},
    )
    await record_event(
        db,
        event_type=EventType.deal_created,
        organization_id=org_id,
        payload={
            "deal_id": deal.id,
            "owner_id": deal.owner_id,
            "stage": deal.stage.value,
            "value": deal.value,
            "actor_user_id": user.id,
        },
    )
    await db.commit()
    await invalidate_dashboard_cache(org_id)
    await db.refresh(deal)
    return deal


@router.get("/{deal_id}", response_model=DealOut)
async def get_deal(
    deal_id: uuid.UUID,
    _: User = Depends(get_current_user),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
) -> Deal:
    return await _get_deal_or_404(db, deal_id, org_id)


@router.patch("/{deal_id}", response_model=DealOut)
async def update_deal(
    deal_id: uuid.UUID,
    payload: DealUpdate,
    user: User = Depends(get_current_user),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
    if_match: str | None = Header(default=None, alias="If-Match"),
) -> Deal:
    deal = await _get_deal_or_404(db, deal_id, org_id)
    ensure_can_mutate(user, deal.owner_id)
    _check_if_match(deal, if_match)
    changes = payload.model_dump(exclude_unset=True)
    changes.pop("organization_id", None)
    if "custom_fields" in changes:
        changes["custom_fields"] = await validate_custom_fields(
            db,
            org_id,
            "deal",
            changes["custom_fields"],
            existing=deal.custom_fields,
            partial=True,
        )
    for field, value in changes.items():
        setattr(deal, field, value)
    deal.version = deal.version + 1
    await record_audit(
        db,
        actor=user,
        action="deal.update",
        entity_type="deal",
        entity_id=deal.id,
        organization_id=org_id,
        metadata={"fields": list(changes.keys())},
    )
    await record_activity(
        db,
        entity_type=ENTITY_DEAL,
        entity_id=deal.id,
        activity_type=ActivityType.updated,
        organization_id=org_id,
        actor=user,
        metadata={"fields": list(changes.keys())},
    )
    await db.commit()
    await invalidate_dashboard_cache(org_id)
    await db.refresh(deal)
    return deal


@router.post("/{deal_id}/move", response_model=DealOut)
async def move_deal(
    deal_id: uuid.UUID,
    payload: DealStageMove,
    user: User = Depends(get_current_user),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
    if_match: str | None = Header(default=None, alias="If-Match"),
) -> Deal:
    deal = await _get_deal_or_404(db, deal_id, org_id)
    ensure_can_mutate(user, deal.owner_id)
    _check_if_match(deal, if_match)
    prev_stage = deal.stage
    deal.stage = payload.stage
    deal.sort_index = payload.sort_index
    deal.version = deal.version + 1
    await record_audit(
        db,
        actor=user,
        action="deal.move",
        entity_type="deal",
        entity_id=deal.id,
        organization_id=org_id,
        metadata={"from": prev_stage.value, "to": deal.stage.value, "sort_index": deal.sort_index},
    )
    # Outbox fan-out for every stage move + specific events on won/lost.
    # Subscribers can filter on `deal.stage_changed` for the generic
    # case OR react narrowly to `deal.won` / `deal.lost` without
    # parsing the payload (cleaner automation surface).
    if deal.stage != prev_stage:
        await record_activity(
            db,
            entity_type=ENTITY_DEAL,
            entity_id=deal.id,
            activity_type=ActivityType.stage_change,
            organization_id=org_id,
            actor=user,
            metadata={"from": prev_stage.value, "to": deal.stage.value},
        )
        event_payload = {
            "deal_id": deal.id,
            "from": prev_stage.value,
            "to": deal.stage.value,
            "value": deal.value,
            "owner_id": deal.owner_id,
            "actor_user_id": user.id,
        }
        await record_event(
            db,
            event_type=EventType.deal_stage_changed,
            organization_id=org_id,
            payload=event_payload,
        )
        if deal.stage == DealStage.won:
            await record_event(
                db,
                event_type=EventType.deal_won,
                organization_id=org_id,
                payload=event_payload,
            )
        elif deal.stage == DealStage.lost:
            await record_event(
                db,
                event_type=EventType.deal_lost,
                organization_id=org_id,
                payload=event_payload,
            )
    await db.commit()
    await invalidate_dashboard_cache(org_id)
    await db.refresh(deal)
    return deal


@router.delete("/{deal_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_deal(
    deal_id: uuid.UUID,
    user: User = Depends(get_current_user),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
) -> None:
    deal = await _get_deal_or_404(db, deal_id, org_id)
    ensure_can_mutate(user, deal.owner_id)
    deal.deleted_at = datetime.now(UTC)
    await record_audit(
        db,
        actor=user,
        action="deal.soft_delete",
        entity_type="deal",
        entity_id=deal.id,
        organization_id=org_id,
    )
    await db.commit()
    await invalidate_dashboard_cache(org_id)


@router.patch("/{deal_id}/next-action", response_model=DealOut)
async def set_next_action(
    deal_id: uuid.UUID,
    payload: NextActionPayload,
    user: User = Depends(get_current_user),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
    if_match: str | None = Header(default=None, alias="If-Match"),
) -> Deal:
    deal = await _get_deal_or_404(db, deal_id, org_id)
    ensure_can_mutate(user, deal.owner_id)
    check_if_match(
        entity="deal",
        entity_id=deal.id,
        current_version=deal.version,
        if_match=if_match,
    )
    deal.next_action_type = payload.next_action_type
    deal.next_action_at = payload.next_action_at
    deal.version = deal.version + 1
    await record_audit(
        db,
        actor=user,
        action="deal.next_action_set",
        entity_type="deal",
        entity_id=deal.id,
        organization_id=org_id,
        metadata={
            "next_action_type": payload.next_action_type,
            "next_action_at": (
                payload.next_action_at.isoformat() if payload.next_action_at else None
            ),
        },
    )
    await record_activity(
        db,
        entity_type=ENTITY_DEAL,
        entity_id=deal.id,
        activity_type=ActivityType.next_action_set,
        organization_id=org_id,
        actor=user,
        metadata={
            "next_action_type": (
                payload.next_action_type.value if payload.next_action_type else None
            ),
            "next_action_at": (
                payload.next_action_at.isoformat() if payload.next_action_at else None
            ),
        },
    )
    await db.commit()
    await invalidate_dashboard_cache(org_id)
    await db.refresh(deal)
    return deal
