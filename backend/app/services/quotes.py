"""Quote money math + number generation (ADR-016).

Totals are NEVER trusted from the client — the API recomputes them from
the line items on every create/update. Kept here (not in the route) so
the worker and tests can call the same logic.
"""

from __future__ import annotations

import uuid
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Quote
from app.money import ZERO, q2
from app.schemas import MAX_MONEY


def compute_line_total(quantity: Decimal, unit_price: Decimal) -> Decimal:
    return q2(quantity * unit_price)


def recompute_totals(quote: Quote) -> None:
    """Recompute every line_total + the quote's subtotal/tax/total in
    place from `quote.line_items` and `quote.tax_rate`. Mutates the ORM
    objects; the caller owns the flush/commit.

    All money is Decimal (ADR-015) — exact per-line rounding + exact
    summation, no binary-float drift. `tax_rate` is a percentage
    (22 → 22%). Rounding is applied per line and again on the tax so
    the printed numbers always add up.
    """
    subtotal = ZERO
    for item in quote.line_items:
        item.line_total = compute_line_total(item.quantity, item.unit_price)
        subtotal += item.line_total
    subtotal = q2(subtotal)
    tax_amount = q2(subtotal * quote.tax_rate / Decimal(100))
    quote.subtotal = subtotal
    quote.tax_amount = tax_amount
    quote.total = q2(subtotal + tax_amount)
    if quote.total > MAX_MONEY:
        raise HTTPException(status_code=422, detail="The total of this quote is too large.")


def next_in_sequence(current: str | None, prefix: str) -> str:
    """The number after `current`, in the same shape: `Q-000007` gives
    `Q-000008` and `Q-2026-0004` gives `Q-2026-0005`."""
    head, _, tail = (current or "").rpartition("-")
    if not head or not tail.isdecimal():
        return f"{prefix}-000001"
    return f"{head}-{int(tail) + 1:0{len(tail)}d}"


async def next_quote_number(db: AsyncSession, organization_id: uuid.UUID) -> str:
    """Next human-facing quote number for the org, e.g. `Q-000007`.

    The longest, then highest number is the latest. Includes
    soft-deleted rows (`include_deleted=True`) so a deleted quote's
    number is never silently reused while another revision of it may
    still reference the sequence. Callers must hold a per-org advisory
    lock (see `create_quote`) to make the read-then-insert race-safe;
    the `(organization_id, number, version)` unique index is the
    backstop if two creates still collide.
    """
    result = await db.execute(
        select(Quote.number)
        .where(Quote.organization_id == organization_id)
        .order_by(func.length(Quote.number).desc(), Quote.number.desc())
        .limit(1)
        .execution_options(include_deleted=True)
    )
    return next_in_sequence(result.scalar_one_or_none(), "Q")
