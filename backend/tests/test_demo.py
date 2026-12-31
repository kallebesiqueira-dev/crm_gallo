"""One-click demo: private, current, contained and temporary."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import select, text

from app import demo
from app.config import get_settings
from app.demo.texts import texts_for
from app.models import User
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


def test_two_demos_never_meet(client):
    _open(client)
    first = {path: {r.get("id") for r in _rows(client, path)} for path in SCREENS}
    thread = _rows(client, "/api/whatsapp/conversations")[0]["id"]
    _open(client)
    for path in SCREENS:
        ids = {r.get("id") for r in _rows(client, path)} - {None}
        assert not ids & first[path], path
    assert client.get(f"/api/whatsapp/conversations/{thread}").status_code == 404
    res = client.post(
        f"/api/whatsapp/conversations/{thread}/messages", json={"body": "x"}, headers=_csrf(client)
    )
    assert res.status_code == 404


# ---------- every screen has something on it ----------

SCREENS = (
    "/api/companies",
    "/api/customers",
    "/api/leads",
    "/api/deals",
    "/api/quotes",
    "/api/contracts",
    "/api/products",
    "/api/tasks",
    "/api/whatsapp/accounts",
    "/api/whatsapp/conversations",
    "/api/notifications",
    "/api/forms",
    "/api/imports",
    "/api/automations",
    "/api/automations/runs",
    "/api/tags",
    "/api/teams",
    "/api/segments",
    "/api/performance/goals",
    "/api/document-templates",
    "/api/trash",
    "/api/audit",
    "/api/signatures",
    "/api/orgs/current/members",
)


def _rows(client, path):
    res = client.get(path)
    assert res.status_code == 200, f"{path}: {res.text}"
    body = res.json()
    return body["items"] if isinstance(body, dict) else body


@pytest.mark.parametrize("locale", ["en", "de", "fr", "it", "rm", "pt", "es"])
def test_every_screen_is_filled(client, locale):
    _open(client, locale)
    assert [path for path in SCREENS if not _rows(client, path)] == []

    texts = texts_for(locale)
    assert texts.flagship in {c["title"] for c in _rows(client, "/api/contracts")}
    assert {c["status"] for c in _rows(client, "/api/contracts")} == {
        "draft",
        "sent",
        "signed",
        "active",
    }
    assert len(client.get("/api/duplicates?entity_type=lead").json()["groups"]) == 2
    assert len(client.get("/api/performance/summary").json()["leaderboard"]) == 3
    assert client.get("/api/notifications/counts").json()["unread"] == 3
    for kind, path in (("deal", "/api/deals"), ("lead", "/api/leads")):
        entity = _rows(client, path)[0]["id"]
        assert client.get(f"/api/activities?entity_type={kind}&entity_id={entity}").json()


def test_saved_views_find_something(client):
    _open(client)
    for view in _rows(client, "/api/segments"):
        path = {"lead": "/api/leads", "customer": "/api/customers"}[view["entity_type"]]
        assert _rows(client, f"{path}?q={view['filters']['q']}"), view["name"]


def test_contacts_are_made_up(client):
    _open(client)
    people = [p for path in SCREENS[:3] for p in _rows(client, path)]
    assert all(p["email"].endswith(".example") for p in people)
    assert {p["phone"][:9] for p in people if p.get("phone")} <= {"+44 7700 ", "+33 6 39 "}


# ---------- WhatsApp is played out in place ----------


@pytest.fixture
def no_way_out(monkeypatch):
    """Fail on anything that would leave the server."""

    async def refuse(*args, **kwargs):
        raise AssertionError(f"left the demo: {args[:2]}")

    monkeypatch.setattr("app.worker.queue.enqueue", refuse)
    monkeypatch.setattr("app.whatsapp.httpx.AsyncClient", refuse)
    monkeypatch.setattr("app.signing.service.put_object", refuse)


def _thread(client, name):
    return next(
        c for c in _rows(client, "/api/whatsapp/conversations") if c["contact_name"] == name
    )


def test_whatsapp_message_is_delivered_and_answered(client, no_way_out):
    _open(client, "it")
    thread = _thread(client, "Elena Vogel")
    url = f"/api/whatsapp/conversations/{thread['id']}"
    before = client.get(f"{url}/messages").json()

    res = client.post(f"{url}/messages", json={"body": "A domani"}, headers=_csrf(client))
    assert res.status_code == 201, res.text
    assert res.json()["status"] == "delivered"

    after = client.get(f"{url}/messages").json()
    assert len(after) == len(before) + 2
    assert after[-1]["direction"] == "inbound"
    assert after[-1]["body"] in texts_for("it").replies

    react = client.post(
        f"{url}/messages/{after[-1]['id']}/reaction", json={"emoji": "👍"}, headers=_csrf(client)
    )
    assert react.status_code == 201, react.text
    for action, body in (
        ("read", None),
        ("status", {"status": "closed"}),
        ("assign", {"assignee_id": None}),
        ("link", {"customer_id": None}),
        ("convert", {"target": "lead"}),
    ):
        res = client.post(f"{url}/{action}", json=body, headers=_csrf(client))
        assert res.status_code in (200, 201), f"{action}: {res.text}"


def test_a_template_reopens_a_quiet_thread(client, no_way_out):
    _open(client)
    thread = _thread(client, "Ines Costa")
    url = f"/api/whatsapp/conversations/{thread['id']}"
    late = client.post(f"{url}/messages", json={"body": "Hi"}, headers=_csrf(client))
    assert late.status_code == 409

    account = _rows(client, "/api/whatsapp/accounts")[0]["id"]
    template = client.get(f"/api/whatsapp/accounts/{account}/templates").json()[0]
    assert client.get(f"/api/whatsapp/accounts/{account}/profile").json()["about"]
    res = client.post(
        f"{url}/template",
        json={"template_name": template["name"], "body_params": ["Ines", "Monday"]},
        headers=_csrf(client),
    )
    assert res.status_code == 201, res.text
    again = client.post(f"{url}/messages", json={"body": "Hi"}, headers=_csrf(client))
    assert again.status_code == 201, again.text


# ---------- local work is open ----------


def test_forms_work_but_never_collect_from_the_web(client):
    _open(client)
    res = client.post("/api/forms", json={"name": "Mine"}, headers=_csrf(client))
    assert res.status_code == 201, res.text
    form = res.json()
    paused = client.patch(f"/api/forms/{form['id']}", json={"active": False}, headers=_csrf(client))
    assert paused.json()["active"] is False
    for token in {f["token"] for f in _rows(client, "/api/forms")}:
        res = client.post(
            f"/api/public/forms/{token}/submit", json={"name": "Bot"}, headers=_csrf(client)
        )
        assert res.status_code == 404


def test_automations_and_settings_can_be_changed(client):
    _open(client)
    rule = _rows(client, "/api/automations")[0]
    res = client.patch(
        f"/api/automations/{rule['id']}",
        json={"enabled": not rule["enabled"]},
        headers=_csrf(client),
    )
    assert res.json()["enabled"] is not rule["enabled"]
    res = client.post(
        "/api/automations",
        json={"name": "x", "trigger": "deal_won", "action": "create_task", "action_config": {}},
        headers=_csrf(client),
    )
    assert res.status_code == 201, res.text
    res = client.patch(
        "/api/orgs/current/settings", json={"default_currency": "CHF"}, headers=_csrf(client)
    )
    assert res.json() == {"default_currency": "CHF"}


def test_signing_works_only_for_the_visitor(client, no_way_out):
    _open(client)
    contract = next(c for c in _rows(client, "/api/contracts") if c["status"] == "sent")
    res = client.post(
        "/api/signatures",
        json={
            "contract_id": contract["id"],
            "signer_name": "Elena Vogel",
            "signer_email": "elena.vogel@helvetia-glass.example",
        },
        headers=_csrf(client),
    )
    assert res.status_code == 201, res.text
    sent = client.post(f"/api/signatures/{res.json()['id']}/send", headers=_csrf(client))
    link = f"/api/signatures/sign/{sent.json()['signing_url'].rsplit('/', 1)[1]}"

    # The link means nothing to anybody else, signed in or not.
    mine = dict(client.cookies)
    client.cookies.clear()
    assert client.get(link).status_code == 404
    assert client.post(link, json={"typed_name": "Eve"}).status_code == 404
    _open(client)
    assert client.get(link).status_code == 404

    client.cookies.clear()
    client.cookies.update(mine)
    assert client.get(link).status_code == 200
    signed = client.post(link, json={"typed_name": "Elena Vogel"}, headers=_csrf(client))
    assert signed.status_code == 200, signed.text
    assert client.get(f"/api/contracts/{contract['id']}").json()["status"] == "signed"


# ---------- the outside world stays closed ----------


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("POST", "/api/api-keys"),
        ("POST", "/api/orgs"),
        ("POST", "/api/orgs/current/invites"),
        ("POST", "/api/auth/accept-invite"),
        ("POST", "/api/webhooks"),
        ("POST", "/api/billing/checkout"),
        ("POST", "/api/support"),
        ("POST", "/api/attachments"),
        ("POST", "/api/imports"),
        ("POST", f"/api/avatars/user/{uuid4()}"),
        ("POST", "/api/whatsapp/accounts"),
        ("PATCH", f"/api/whatsapp/accounts/{uuid4()}"),
        ("DELETE", f"/api/whatsapp/accounts/{uuid4()}"),
        ("PATCH", f"/api/whatsapp/accounts/{uuid4()}/profile"),
    ],
)
def test_cannot_act_outside_the_app(client, method, path):
    _open(client)
    res = client.request(method, path, json={"name": "x"}, headers=_csrf(client))
    assert res.status_code == 403, res.text
    assert res.json()["detail"] == "demo_not_available"


def test_no_email_is_ever_queued(client, monkeypatch):
    queued = []

    async def record(*args, **kwargs):
        queued.append(args)

    monkeypatch.setattr("app.worker.queue.enqueue", record)
    email = _open(client)["email"]
    res = client.post(
        "/api/auth/password-reset/request", json={"email": email}, headers=_csrf(client)
    )
    assert res.status_code == 204
    assert queued == []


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


def test_purge_leaves_nothing_behind(client):
    old = _open(client)
    org = old["last_active_org_id"]
    client.post("/api/forms", json={"name": "Mine"}, headers=_csrf(client))
    with AdminSession() as s:
        tables = s.scalars(
            text(
                "SELECT table_name FROM information_schema.columns"
                " WHERE table_schema = 'public' AND column_name = 'organization_id'"
            )
        ).all()

        def left():
            return {
                table: count
                for table in tables
                if (
                    count := s.execute(
                        text(f"SELECT count(*) FROM {table} WHERE organization_id = :o"), {"o": org}
                    ).scalar_one()
                )
            }

        team = select(User.id).where(User.last_active_org_id == org)
        members = s.scalars(team).all()
        assert len(members) == 3
        assert len(left()) > 20
        s.execute(
            text(
                "INSERT INTO auth_refresh_sessions (token_hash, user_id, session_id, created_at,"
                " last_seen_at, user_agent, ip_address, expires_at) VALUES"
                " ('pytest-demo', :u, 'pytest-demo', now(), now(), '', '', now())"
            ),
            {"u": old["id"]},
        )
        s.execute(
            text("UPDATE organizations SET created_at = now() - interval '25 hours' WHERE id = :o"),
            {"o": org},
        )
        s.commit()

        _open(client)
        s.expire_all()
        assert left() == {}
        assert s.scalars(select(User.id).where(User.id.in_(members))).all() == []
        sessions = text("SELECT count(*) FROM auth_refresh_sessions WHERE user_id = :u")
        assert s.execute(sessions, {"u": old["id"]}).scalar_one() == 0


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


def test_documents_download_without_a_worker(client, monkeypatch):
    """The hosted demo has no Redis, so a PDF is drawn on the spot."""
    _open(client)
    monkeypatch.setattr("app.api._documents.redis_backed", lambda: False)
    for path in ("/api/quotes", "/api/contracts"):
        entity = _rows(client, path)[0]["id"]
        res = client.post(f"{path}/{entity}/pdf", headers=_csrf(client))
        assert client.get(res.json()["download_url"]).content.startswith(b"%PDF")
