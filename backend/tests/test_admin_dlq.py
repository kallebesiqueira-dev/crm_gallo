"""Coverage for the admin dead-letter-queue inspector (/api/admin/dlq).

Admin-only Redis-backed view of terminally-failed jobs. These cover the
authz gate and the list/count/purge contract; seeding a real dead job needs
the worker, so the happy path asserts the empty/purged state deterministically.
"""

from __future__ import annotations

from app.config import get_settings

settings = get_settings()


def test_dlq_requires_auth(client):
    assert client.get("/api/admin/dlq").status_code == 401
    assert client.get("/api/admin/dlq/count").status_code == 401


def test_dlq_non_admin_forbidden(other_client):
    # Not a platform admin → blocked.
    assert other_client.get("/api/admin/dlq").status_code == 403
    assert other_client.get("/api/admin/dlq/count").status_code == 403
    assert other_client.delete("/api/admin/dlq").status_code == 403


def test_dlq_org_admin_without_platform_role_forbidden(admin_client, monkeypatch):
    # Every self-signup is admin of its own org; that must not expose the
    # global queue (it holds other orgs' failed jobs).
    monkeypatch.setattr(settings, "platform_admin_emails", "")
    assert admin_client.get("/api/admin/dlq").status_code == 403
    assert admin_client.get("/api/admin/dlq/count").status_code == 403
    assert admin_client.delete("/api/admin/dlq").status_code == 403


def test_dlq_list_count_and_purge(admin_client, admin_user, monkeypatch):
    monkeypatch.setattr(settings, "platform_admin_emails", admin_user.email)
    # Purge first so the view is deterministic regardless of prior state.
    assert admin_client.delete("/api/admin/dlq").status_code == 204

    listed = admin_client.get("/api/admin/dlq")
    assert listed.status_code == 200
    assert listed.json() == []

    count = admin_client.get("/api/admin/dlq/count")
    assert count.status_code == 200
    assert count.json() == {"count": 0}
