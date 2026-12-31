"""PDFs drawn in-process, and what a server without a worker answers."""

from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal
from types import SimpleNamespace

import pytest
from sqlalchemy.orm import Session

from app.models import Organization, Quote
from app.pdf import labels
from app.pdf.document import _plain, render_document
from app.services.quotes import next_in_sequence
from app.worker import queue
from tests.conftest import CsrfAwareClient

_PARTIES = {
    "org_name": "Atelier Lumière",
    "customer_name": "Zoë Müller (Glashütte AG)",
    "owner_name": "João Façade",
    "currency": "EUR",
    "created_at": date(2026, 12, 3),
}
_CONTEXTS = {
    "quote": {
        **_PARTIES,
        "number": "Q-2026-0007",
        "version": 2,
        "status": "sent",
        "title": "Vitrine <b>& montagem",
        "valid_until": date(2027, 1, 31),
        "notes": "50 % à l'acceptation\n\n<script>",
        "subtotal": Decimal("100"),
        "tax_rate": Decimal("8.100"),
        "tax_amount": Decimal("8.10"),
        "total": Decimal("108.10"),
        "line_items": [
            {
                "description": "Lâmpada",
                "quantity": Decimal("1.500"),
                "unit_price": Decimal("66.67"),
                "line_total": Decimal("100"),
            }
        ],
    },
    "contract": {
        **_PARTIES,
        "number": "C-000001",
        "version": 1,
        "status": "active",
        "title": "Wartungsvertrag",
        "value": Decimal("24000"),
        "effective_date": date(2027, 1, 1),
        "end_date": None,
        "auto_renew": True,
        "renewal_term_months": 12,
        "body": "1. Umfang\n\n2. Dauer",
        "notes": None,
    },
    "deal": {
        **_PARTIES,
        "customer_name": None,
        "deal_title": "Flagship",
        "value": Decimal("48500"),
        "stage": "proposal_sent",
        "expected_close_date": None,
        "description": None,
    },
}


@pytest.fixture
def no_worker(monkeypatch):
    for module in ("app.api._documents", "app.api.leads", "app.worker.queue"):
        monkeypatch.setattr(f"{module}.redis_backed", lambda: False)


def _quote(client: CsrfAwareClient, **fields) -> dict:
    r = client.post(
        "/api/quotes",
        json={
            "title": "Reforma",
            "line_items": [{"description": "x", "quantity": 1, "unit_price": 10}],
            **fields,
        },
    )
    assert r.status_code == 201, r.text
    return r.json()


# ---------- Rendering ----------


@pytest.mark.parametrize("locale", ["en", "pt", "it", "es", "fr", "de", "rm", "xx", None])
@pytest.mark.parametrize("kind", ["quote", "contract", "deal"])
def test_renders_every_document_in_every_language(kind, locale):
    pdf = render_document(kind, _CONTEXTS[kind], locale)
    assert pdf.startswith(b"%PDF-")
    assert pdf.rstrip().endswith(b"%%EOF")


def test_long_documents_flow_over_several_pages():
    item = {**_CONTEXTS["quote"]["line_items"][0], "description": "W" * 500}
    pdf = render_document("quote", {**_CONTEXTS["quote"], "line_items": [item] * 60}, "en")
    assert pdf.count(b"/Type /Page\n") > 2
    body = "\n".join(["Lorem ipsum " * 80] * 60)
    pdf = render_document("contract", {**_CONTEXTS["contract"], "body": body}, "en")
    assert pdf.count(b"/Type /Page\n") > 2


def test_quote_without_line_items_renders():
    assert render_document("quote", {**_CONTEXTS["quote"], "line_items": []}, "de")


def test_text_keeps_accents_and_replaces_what_the_fonts_lack():
    assert _plain("é ç ü € ß ñ") == "é ç ü € ß ñ"
    assert _plain("Łukasz Şahin 😀 Ж") == "Lukasz Sahin  ?"


def test_amounts_and_dates_follow_the_language():
    nbsp = "\u00a0"
    assert labels.format_money(Decimal("1234.5"), "EUR", "en") == "€1,234.50"
    assert labels.format_money(Decimal("1234.5"), "EUR", "pt") == f"€{nbsp}1.234,50"
    assert labels.format_money(Decimal("1234.5"), "CHF", "de") == f"CHF{nbsp}1’234.50"  # noqa: RUF001
    assert labels.format_money(Decimal("1234.5"), "EUR", "it") == f"1.234,50{nbsp}€"
    assert labels.format_quantity(Decimal("10.000"), "en") == "10"
    assert labels.format_quantity(Decimal("1.500"), "it") == "1,5"
    assert labels.format_date(date(2027, 1, 5), "en") == "5 Jan 2027"
    assert labels.format_date(date(2027, 1, 5), "de") == "05.01.2027"
    assert labels.language_of("rm") == "de"


# ---------- Endpoints ----------


def test_download_returns_the_file(admin_client: CsrfAwareClient):
    quote = _quote(admin_client)
    assert admin_client.post(f"/api/quotes/{quote['id']}/send").status_code == 200
    assert admin_client.post(f"/api/quotes/{quote['id']}/accept").status_code == 200
    contract = admin_client.post(f"/api/contracts/from-quote/{quote['id']}").json()
    deal = admin_client.post("/api/deals", json={"title": "Terraço de verão"}).json()

    for path, name in (
        (f"/api/quotes/{quote['id']}/pdf", quote["number"]),
        (f"/api/contracts/{contract['id']}/pdf?locale=fr", contract["number"]),
        (f"/api/deals/{deal['id']}/pdf", "Terraco-de-verao"),
    ):
        r = admin_client.get(path)
        assert r.status_code == 200, r.text
        assert r.headers["content-type"] == "application/pdf"
        assert r.headers["content-disposition"] == f'attachment; filename="{name}.pdf"'
        assert r.content.startswith(b"%PDF-")


def test_download_of_another_org_is_404(
    admin_client: CsrfAwareClient, db: Session, other_org: Organization
):
    foreign = Quote(organization_id=other_org.id, number="Q-000001", title="Secret")
    db.add(foreign)
    db.commit()
    assert admin_client.get(f"/api/quotes/{foreign.id}/pdf").status_code == 404


def test_generate_without_worker_points_at_the_download(admin_client: CsrfAwareClient, no_worker):
    quote = _quote(admin_client)
    for _ in range(2):  # a second click is not "already queued"
        r = admin_client.post(f"/api/quotes/{quote['id']}/pdf")
        assert r.status_code == 202
        assert r.json() == {"queued": False, "download_url": f"/api/quotes/{quote['id']}/pdf"}
    assert admin_client.get(r.json()["download_url"]).status_code == 200


def test_generate_with_worker_still_queues(admin_client: CsrfAwareClient, monkeypatch):
    calls = []

    async def fake_enqueue(*args, **kwargs):
        calls.append((args, kwargs["dedupe_key"]))
        return SimpleNamespace(job_id="job-1")

    monkeypatch.setattr("app.api._documents.redis_backed", lambda: True)
    monkeypatch.setattr("app.api._documents.enqueue", fake_enqueue)
    quote = _quote(admin_client)
    r = admin_client.post(f"/api/quotes/{quote['id']}/pdf")
    assert r.json() == {"queued": True, "job_id": "job-1"}
    (args, dedupe_key) = calls[0]
    assert args[:2] == ("generate_quote_pdf", quote["id"])
    assert dedupe_key == f"quote_pdf:{quote['id']}"


async def test_refused_job_leaves_no_dedupe_key(no_worker, monkeypatch):
    def fail():
        raise AssertionError("the dedupe key must not be written")

    monkeypatch.setattr(queue, "get_redis", fail)
    with pytest.raises(queue.HTTPException) as refused:
        await queue.enqueue("score_lead", "x", dedupe_key=str(uuid.uuid4()))
    assert refused.value.status_code == 503


# ---------- Lead scoring ----------


def test_score_async_without_worker_scores_at_once(
    admin_client: CsrfAwareClient, no_worker, monkeypatch
):
    monkeypatch.setattr("app.services.ai_scoring.is_configured", lambda: False)
    lead = admin_client.post(
        "/api/leads", json={"first_name": "Ana", "last_name": "Lima", "email": "a@example.com"}
    ).json()
    r = admin_client.post(f"/api/leads/{lead['id']}/score-async")
    assert r.status_code == 202
    assert r.json() == {"queued": False, "scored": True}
    score = admin_client.get(f"/api/leads/{lead['id']}/score").json()
    assert score["score"] > 0
    assert "budget" in score["risk_analysis"]


async def test_score_without_ai_speaks_the_readers_language(monkeypatch):
    from app.models import Lead, LeadStage
    from app.services import ai_scoring

    async def broken(**_):
        raise ai_scoring.LLMError("Ollama: secret-host refused the connection")

    monkeypatch.setattr(ai_scoring, "is_configured", lambda: True)
    monkeypatch.setattr(ai_scoring, "chat_completion", broken)
    lead = Lead(first_name="A", last_name="B", phone="1", stage=LeadStage.negotiation)
    result = await ai_scoring.score_lead(lead, "pt")
    assert result["next_action"].startswith("Ligue")
    assert "orçamento" in result["risk_analysis"]
    assert "secret-host" not in result["risk_analysis"]


# ---------- Numbers and limits ----------


@pytest.mark.parametrize(
    ("current", "expected"),
    [
        (None, "Q-000001"),
        ("Q-000009", "Q-000010"),
        ("Q-2026-0004", "Q-2026-0005"),
        ("Q-2026-9999", "Q-2026-10000"),
        ("imported", "Q-000001"),
    ],
)
def test_next_number_keeps_the_shape_of_the_last(current, expected):
    assert next_in_sequence(current, "Q") == expected


def test_quotes_after_a_yearly_number_never_collide(
    admin_client: CsrfAwareClient, db: Session, test_org: Organization
):
    """The sample workspace numbers its quotes `Q-<year>-<n>`: the second
    quote a visitor created used to answer 409."""
    db.add(Quote(organization_id=test_org.id, number="Q-2026-0005", title="Sample"))
    db.commit()
    numbers = [_quote(admin_client)["number"] for _ in range(3)]
    assert numbers == ["Q-2026-0006", "Q-2026-0007", "Q-2026-0008"]


@pytest.mark.parametrize(
    ("path", "payload"),
    [
        ("/api/leads", {"first_name": "A", "last_name": "B", "budget": 10**12}),
        ("/api/leads", {"first_name": "A", "last_name": "B", "phone": "1" * 51}),
        ("/api/deals", {"title": "A", "value": 10**12}),
        (
            "/api/quotes",
            {
                "title": "A",
                "line_items": [{"description": "x", "quantity": 10**6, "unit_price": 10**6}],
            },
        ),
    ],
)
def test_values_a_column_cannot_hold_are_422(admin_client: CsrfAwareClient, path, payload):
    assert admin_client.post(path, json=payload).status_code == 422


def test_duplicate_template_name_says_so(admin_client: CsrfAwareClient):
    first = admin_client.post("/api/document-templates", json={"name": "Padrão"})
    assert first.status_code == 201
    second = admin_client.post("/api/document-templates", json={"name": "Padrão"})
    assert second.status_code == 409
    assert "name already exists" in second.json()["detail"]
