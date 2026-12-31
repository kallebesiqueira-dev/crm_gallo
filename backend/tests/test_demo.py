"""One-click demo: private, current, contained and temporary."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text

from app import demo
from app.config import get_settings
from tests.conftest import AdminSession


def _wipe() -> None:
    with AdminSession() as s:
        s.execute(text("DELETE FROM users WHERE email LIKE '%@demo.gallo-crm.dev'"))
        s.execute(text("DELETE FROM organizations WHERE slug LIKE 'demo-%'"))
        s.commit()


@pytest.fixture(autouse=True)
def _demo_on(monkeypatch):
    _wipe()
    monkeypatch.setattr(demo, "demo_open", lambda: True)
    yield
    _wipe()


def _open(client, locale="en"):
    client.cookies.clear()
    res = client.post("/api/auth/demo", json={"locale": locale})
    assert res.status_code == 200, res.text
    return res.json()["user"]


def _csrf(client):
    return {"X-CSRF-Token": client.cookies.get("csrf_token")}


def test_opens_signed_in_with_current_data(client):
    user = _open(client, "it")
    assert user["locale"] == "it"

    stats = client.get("/api/dashboard/stats").json()
    assert stats["monthly_revenue"][-1]["month"] == f"{datetime.now(UTC):%Y-%m}"
    assert all(m["value_eur"] > 0 for m in stats["monthly_revenue"])

    today = client.get("/api/dashboard/hoje").json()
    assert today["today_deals"]
    assert today["today_tasks"]


def test_each_visitor_has_a_private_workspace(client):
    first = _open(client)
    res = client.post("/api/companies", json={"name": "Only mine"}, headers=_csrf(client))
    assert res.status_code == 201, res.text

    second = _open(client)
    assert second["last_active_org_id"] != first["last_active_org_id"]
    assert "Only mine" not in client.get("/api/companies").text


@pytest.mark.parametrize("path", ["/api/api-keys", "/api/orgs", "/api/webhooks"])
def test_cannot_act_outside_the_app(client, path):
    _open(client)
    res = client.post(path, json={"name": "x"}, headers=_csrf(client))
    assert res.status_code == 403
    assert res.json()["detail"] == "demo_not_available"


def test_cannot_shed_the_demo_address(client):
    _open(client)
    res = client.patch("/api/auth/me", json={"email": "me@example.com"}, headers=_csrf(client))
    assert res.status_code == 403


def test_no_password_opens_a_demo_account(client):
    email = _open(client)["email"]
    client.cookies.clear()
    for password in ("!", "demo", "password"):
        res = client.post("/api/auth/login", data={"username": email, "password": password})
        assert res.status_code == 401, res.text


def test_a_customer_called_demo_is_never_deleted(client):
    with AdminSession() as s:
        s.execute(
            text(
                "INSERT INTO organizations (id, name, slug, plan, billing_cycle, created_at)"
                " VALUES (gen_random_uuid(), 'Demo Ltd', 'demo-ltd-pytest', 'free', 'monthly',"
                " now() - interval '90 days')"
            )
        )
        s.commit()
    _open(client)
    with AdminSession() as s:
        found = s.execute(
            text("SELECT count(*) FROM organizations WHERE slug = 'demo-ltd-pytest'")
        ).scalar_one()
    assert found == 1


def test_expired_workspaces_are_removed(client):
    old = _open(client)
    with AdminSession() as s:
        stale = datetime.now(UTC) - demo.DEMO_TTL - timedelta(minutes=1)
        s.execute(text("UPDATE users SET created_at=:t WHERE id=:i"), {"t": stale, "i": old["id"]})
        s.execute(
            text("UPDATE organizations SET created_at=:t WHERE id=:i"),
            {"t": stale, "i": old["last_active_org_id"]},
        )
        s.commit()
    _open(client)
    with AdminSession() as s:
        left = s.execute(
            text("SELECT count(*) FROM organizations WHERE slug LIKE 'demo-%'")
        ).scalar_one()
    assert left == 1


def test_oldest_makes_room_when_full(client, monkeypatch):
    monkeypatch.setattr(demo, "DEMO_MAX_LIVE", 2)
    first, second, third = (_open(client)["last_active_org_id"] for _ in range(3))
    with AdminSession() as s:
        left = {
            str(i)
            for i in s.execute(
                text("SELECT id FROM organizations WHERE slug LIKE 'demo-%'")
            ).scalars()
        }
    assert first not in left
    assert {second, third} <= left


def test_works_where_admins_need_mfa(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "mfa_required_for_privileged", True)
    _open(client)
    assert client.get("/api/dashboard/stats").status_code == 200


def test_closed_by_default(client, monkeypatch):
    monkeypatch.setattr(demo, "demo_open", lambda: False)
    assert client.post("/api/auth/demo", json={}).status_code == 404


def test_says_when_there_is_no_worker(client, monkeypatch):
    """The hosted demo has no Redis, so queued work must answer, not hang."""
    _open(client)
    quote = client.get("/api/quotes").json()["items"][0]["id"]
    monkeypatch.setattr("app.worker.queue.redis_backed", lambda: False)
    res = client.post(f"/api/quotes/{quote}/pdf", headers=_csrf(client))
    assert res.status_code == 503
    assert "worker" in res.json()["detail"]
