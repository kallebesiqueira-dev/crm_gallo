"""Counters that hold across server instances: what anonymous visitors may use.

A serverless deploy has no shared memory, so in-process limits reset with
every instance. These live in one small Postgres table, outside any company.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import text

from app.config import get_settings
from app.database import SessionLocal

# Per demo workspace, far above what a presentation needs.
DEMO_AI_ACTIONS = 40
DEMO_CHANGES = 400


async def spend(name: str, limit: int) -> bool:
    """Count one use of `name`; False once `limit` is passed.

    Uses a session of its own, so the caller's transaction is left alone."""
    async with SessionLocal() as db:
        uses = await db.scalar(
            text(
                "INSERT INTO usage_counters (name, uses) VALUES (:name, 1) "
                "ON CONFLICT (name) DO UPDATE SET uses = usage_counters.uses + 1 RETURNING uses"
            ),
            {"name": name},
        )
        await db.commit()
    return uses <= limit


async def spend_shared_ai() -> bool:
    """One AI answer out of the day's allowance for people without an account."""
    return await spend(f"ai:{datetime.now(UTC):%Y-%m-%d}", get_settings().shared_ai_daily_limit)


async def spend_demo_ai(org_id: uuid.UUID) -> bool:
    return await spend(f"demo-ai:{org_id}", DEMO_AI_ACTIONS) and await spend_shared_ai()


async def spend_demo_change(org_id: uuid.UUID) -> bool:
    return await spend(f"demo-changes:{org_id}", DEMO_CHANGES)
