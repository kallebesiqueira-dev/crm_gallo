"""Role checks follow the membership role in the ACTIVE org.

Every self-signup owns its own workspace, so its legacy global
`User.role` is `admin`. When that person is invited into ANOTHER org as a
sales_agent, the role that counts there is the membership role — trusting
`User.role` let the invitee act as that org's admin (admin-only routes and
the admin/manager bypass of the ownership check).
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import Lead, Organization, OrgMembership, User, UserRole
from tests.conftest import CsrfAwareClient, _login


def _invite_as_sales_agent(db: Session, user: User, org: Organization) -> None:
    """`user` (admin of its own org) joins `org` as sales_agent and makes it active."""
    db.add(OrgMembership(user_id=user.id, organization_id=org.id, role=UserRole.sales_agent))
    db.get(User, user.id).last_active_org_id = org.id
    db.commit()


def test_global_admin_invited_as_sales_agent_cannot_use_admin_routes(
    client: CsrfAwareClient,
    db: Session,
    test_org: Organization,
    admin_user: User,
    foreign_user: User,
):
    assert foreign_user.role == UserRole.admin  # admin of other_org
    _invite_as_sales_agent(db, foreign_user, test_org)
    _login(client, foreign_user.email)

    r = client.get("/api/audit")
    assert r.status_code == 403


def test_global_admin_invited_as_sales_agent_cannot_mutate_others_records(
    client: CsrfAwareClient,
    db: Session,
    test_org: Organization,
    admin_user: User,
    foreign_user: User,
):
    lead = Lead(
        organization_id=test_org.id, first_name="Owned", last_name="ByAdmin", owner_id=admin_user.id
    )
    db.add(lead)
    db.commit()
    db.refresh(lead)

    _invite_as_sales_agent(db, foreign_user, test_org)
    _login(client, foreign_user.email)

    r = client.patch(f"/api/leads/{lead.id}", json={"stage": "qualified"})
    assert r.status_code == 403


def test_admin_keeps_admin_rights_in_own_org(
    admin_client: CsrfAwareClient,
):
    r = admin_client.get("/api/audit")
    assert r.status_code == 200


def test_stale_active_org_without_membership_falls_back(
    client: CsrfAwareClient,
    db: Session,
    test_org: Organization,
    other_org: Organization,
    foreign_user: User,
):
    """A pinned org the user no longer belongs to must not grant access."""
    db.get(User, foreign_user.id).last_active_org_id = test_org.id  # no membership there
    db.commit()
    _login(client, foreign_user.email)

    r = client.get("/api/leads")
    assert r.status_code == 200
    db.expire_all()
    assert db.get(User, foreign_user.id).last_active_org_id == other_org.id
