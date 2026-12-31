"""The numbers the in-app assistant may talk about, as a short text."""

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Customer, Deal, DealStage, Lead, LeadStage, Task, TaskStatus

MAX_DEALS = 20
MAX_ROWS = 10
_CLOSED = (DealStage.won, DealStage.lost)


def _word(value: object) -> str:
    """Some enum columns come back as plain strings, others as members."""
    return str(getattr(value, "value", value))


async def workspace_facts(db: AsyncSession, org_id: uuid.UUID) -> str:
    now = datetime.now(UTC)
    month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    before = (month - timedelta(days=1)).replace(day=1)

    deals = (
        await db.execute(
            select(Deal, Customer.first_name, Customer.last_name, Customer.company)
            .outerjoin(Customer, Deal.customer_id == Customer.id)
            .where(Deal.organization_id == org_id, Deal.stage.notin_(_CLOSED))
            .order_by(Deal.value.desc())
            .limit(MAX_DEALS)
        )
    ).all()
    open_count = await db.scalar(
        select(func.count())
        .select_from(Deal)
        .where(Deal.organization_id == org_id, Deal.stage.notin_(_CLOSED))
    )
    this_month = Deal.updated_at >= month
    won = (
        await db.execute(
            select(
                Deal.currency,
                func.count().filter(this_month),
                func.sum(Deal.value).filter(this_month),
                func.count().filter(~this_month),
                func.sum(Deal.value).filter(~this_month),
            )
            .where(
                Deal.organization_id == org_id,
                Deal.stage == DealStage.won,
                Deal.updated_at >= before,
            )
            .group_by(Deal.currency)
        )
    ).all()
    leads = (
        await db.scalars(
            select(Lead)
            .where(
                Lead.organization_id == org_id,
                Lead.stage.notin_((LeadStage.won, LeadStage.lost)),
            )
            .order_by(Lead.ai_score.desc().nullslast())
            .limit(MAX_ROWS)
        )
    ).all()
    tasks = (
        await db.scalars(
            select(Task)
            .where(Task.organization_id == org_id, Task.status != TaskStatus.done)
            .order_by(Task.due_date.asc().nullslast())
            .limit(MAX_ROWS)
        )
    ).all()

    lines = [f"Now: {now:%A %Y-%m-%d %H:%M} UTC.", f"Open deals: {open_count or 0}, largest first."]
    for deal, first, last, company in deals:
        who = " ".join(x for x in (first, last) if x) or "no contact"
        action = "none planned"
        if deal.next_action_at:
            kind = _word(deal.next_action_type) if deal.next_action_type else "follow-up"
            late = ", LATE" if deal.next_action_at < now else ""
            action = f"{kind} on {deal.next_action_at:%Y-%m-%d}{late}"
        lines.append(
            f"- {deal.title} | {deal.value:.0f} {_word(deal.currency)} | {_word(deal.stage)} | "
            f"{deal.probability}% | {who}{f', {company}' if company else ''} | "
            f"closes {deal.expected_close_date or 'undated'} | next: {action}"
        )
    for title, n, total in (("Won this month", 1, 2), ("Won last month", 3, 4)):
        sums = [f"{row[total]:.0f} {_word(row[0])} in {row[n]} deals" for row in won if row[n]]
        lines.append(f"{title}: {', '.join(sums) or 'nothing'}.")
    lines.append("Open leads, best score first:")
    lines += [
        f"- {x.first_name} {x.last_name}, {x.company or 'no company'} | {_word(x.stage)} | "
        f"score {x.ai_score if x.ai_score is not None else 'none'}"
        for x in leads
    ] or ["- none"]
    lines.append("Open tasks:")
    lines += [
        f"- {x.title} | due {x.due_date or 'undated'} | {_word(x.priority)}" for x in tasks
    ] or ["- none"]
    return "\n".join(lines)
