"""One-click demo: every visitor gets a private workspace that expires.

A single shared demo account goes stale (its "today" is the day it was
seeded) and whatever one visitor types is what the next one sees. Here
each click builds a small company whose dates are relative to now, and
workspaces older than `DEMO_TTL` are deleted on the way.

Inside it a visitor can do everything that stays in the database. What would
reach the outside world is either played out in place (WhatsApp, signatures)
or closed by `block_demo_writes`.
"""

from __future__ import annotations

import secrets
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import Depends, HTTPException, Request
from sqlalchemy import delete, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import SessionLocal, set_current_org_id
from app.demo.seed import fill_workspace
from app.demo.texts import texts_for
from app.deps import get_current_user, oauth2_scheme
from app.models import (
    DEMO_EMAIL_DOMAIN,
    SHARED_DEMO_EMAIL,
    BillingCycle,
    Currency,
    Organization,
    OrgMembership,
    Plan,
    User,
    UserRole,
)
from app.security import hash_password

DEMO_SLUG_PREFIX = "demo-"
DEMO_TTL = timedelta(hours=24)
# Ceiling on live workspaces, so a script cannot fill the database. The
# oldest one makes room for the next visitor.
DEMO_MAX_LIVE = 100


def demo_open() -> bool:
    """On for deploys backed by the Neon demo database, or when asked for."""
    settings = get_settings()
    return settings.demo_enabled or bool(settings.neon_database_url)


async def block_demo_writes(
    request: Request,
    bearer: str | None = Depends(oauth2_scheme),
) -> None:
    """Keep anonymous visitors away from anything that leaves the app:
    invitations, webhooks, uploads, payments, API keys and new workspaces.

    Reads through a session of its own: the request's transaction must begin
    after its route has named the tenant, or row-level security hides the row
    (public signing links resolve their tenant from the token)."""
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return
    try:
        async with SessionLocal() as db:
            user = await get_current_user(request, bearer, db)
    except HTTPException:
        return  # not signed in: the route's own auth decides
    if user.is_demo:
        raise HTTPException(status_code=403, detail="demo_not_available")


def _demo_member():
    return or_(User.email.endswith(f"@{DEMO_EMAIL_DOMAIN}"), User.email == SHARED_DEMO_EMAIL)


async def hidden_from(request: Request, db: AsyncSession, org_id: uuid.UUID) -> bool:
    """Whether a public link into this workspace must look dead to the caller.

    A visitor writes the title and the signer of a document. Open to anyone,
    its signing link would be a page of ours that a stranger can fill with
    any words and send around; so a demo link opens only in the browser of
    the visitor who made it."""
    if not await is_demo_org(db, org_id):
        return False
    try:
        user = await get_current_user(request, None, db)
    except HTTPException:
        return True
    return user.last_active_org_id != org_id


async def is_demo_org(db: AsyncSession, org_id: uuid.UUID) -> bool:
    found = await db.scalar(
        select(OrgMembership.user_id)
        .join(User, User.id == OrgMembership.user_id)
        .where(OrgMembership.organization_id == org_id, _demo_member())
        .limit(1)
    )
    return found is not None


async def purge_old(db: AsyncSession) -> None:
    """Drop expired workspaces, then the oldest ones above the ceiling."""
    # The slug alone is not proof: a customer may well be called "Demo Ltd".
    demos = select(Organization.id).where(
        Organization.slug.startswith(DEMO_SLUG_PREFIX),
        Organization.memberships.any(
            OrgMembership.user.has(User.email.endswith(f"@{DEMO_EMAIL_DOMAIN}"))
        ),
    )
    newest_first = demos.order_by(Organization.created_at.desc())
    old = (
        await db.scalars(
            demos.where(Organization.created_at < datetime.now(UTC) - DEMO_TTL).union(
                newest_first.offset(DEMO_MAX_LIVE - 1)
            )
        )
    ).all()
    await db.execute(
        text("DELETE FROM usage_counters WHERE created_at < now() - interval '2 days'")
    )
    if not old:
        await db.commit()
        return
    visitors = (
        await db.scalars(
            select(User.id).where(
                User.last_active_org_id.in_(old), User.email.endswith(f"@{DEMO_EMAIL_DOMAIN}")
            )
        )
    ).all()
    # Everything a workspace holds goes with it (ON DELETE CASCADE), except
    # the audit log: it is append-only, so its rows stay without org or actor.
    await db.execute(delete(Organization).where(Organization.id.in_(old)))
    await db.execute(delete(User).where(User.id.in_(visitors)))
    # Sessions kept in Postgres have no foreign key to follow.
    await db.execute(
        text("DELETE FROM auth_refresh_sessions WHERE user_id = ANY(:ids)"),
        {"ids": [str(i) for i in visitors]},
    )
    await db.commit()


async def create_workspace(db: AsyncSession, locale: str) -> User:
    """Build a workspace and return its owner. Commits."""
    key = secrets.token_hex(8)
    now = datetime.now(UTC)
    org = Organization(
        name="Atelier Nord",
        slug=f"{DEMO_SLUG_PREFIX}{key}",
        plan=Plan.premium,
        billing_cycle=BillingCycle.yearly,
        default_currency=Currency.EUR,
        plan_started_at=now,
    )
    db.add(org)
    await db.flush()
    user = User(
        email=f"{key}@{DEMO_EMAIL_DOMAIN}",
        full_name="Mara Keller",
        # A password nobody has seen, so the only way in is the session.
        hashed_password=hash_password(secrets.token_urlsafe(32)),
        role=UserRole.admin,
        locale=locale,
        display_currency=Currency.EUR,
        is_active=True,
        email_verified=True,
        last_active_org_id=org.id,
    )
    db.add(user)
    await db.flush()
    db.add(OrgMembership(user_id=user.id, organization_id=org.id, role=UserRole.admin))
    await db.commit()
    # The RLS setting is applied when a transaction begins, so the rows
    # below need a fresh one that already knows the tenant.
    set_current_org_id(org.id)
    await fill_workspace(db, org, user, texts_for(locale))
    await db.commit()
    return user
