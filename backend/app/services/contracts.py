"""Contract number generation (ADR-016).

Mirrors `app/services/quotes.next_quote_number` — a per-org, zero-padded
human-facing identifier (`C-000007`). Kept out of the route so the
worker and tests can call the same logic.
"""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Contract
from app.services.quotes import next_in_sequence


async def next_contract_number(db: AsyncSession, organization_id: uuid.UUID) -> str:
    """Next human-facing contract number for the org, e.g. `C-000007`.

    The longest, then highest number is the latest. Includes
    soft-deleted rows (`include_deleted=True`) so a deleted contract's
    number is never silently reused while another revision of it may
    still reference the sequence. Callers must hold a per-org advisory
    lock (see `create_contract`) to make the read-then-insert race-safe;
    the `(organization_id, number, version)` unique index is the backstop
    if two creates still collide.
    """
    result = await db.execute(
        select(Contract.number)
        .where(Contract.organization_id == organization_id)
        .order_by(func.length(Contract.number).desc(), Contract.number.desc())
        .limit(1)
        .execution_options(include_deleted=True)
    )
    return next_in_sequence(result.scalar_one_or_none(), "C")
