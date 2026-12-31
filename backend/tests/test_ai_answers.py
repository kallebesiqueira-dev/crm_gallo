"""AI answers follow the page's language and never show Markdown."""

import asyncio

import pytest

from app.services import ai_assistant, chatbot
from app.services.ai_language import LANGUAGES, house_style, plain
from app.services.llm import LLMError


def test_plain_removes_markdown():
    text = "## Planos\n\n\n\n**Free**: *zero*\n* um\n• dois\n---\nVeja [aqui](https://x.com)"
    assert plain(text) == "Planos\n\nFree: zero\n- um\n- dois\n\nVeja aqui (https://x.com)"


@pytest.mark.parametrize(
    "text", ["joao_da_silva@x.com", "2 * 3 * 4 = 24", "€19, €39", "- um\n- dois"]
)
def test_plain_leaves_ordinary_text_alone(text):
    assert plain(text) == text


def _capture(monkeypatch, module, answer):
    seen = {}

    async def fake(messages, system="", **_):
        seen.update(system=system, messages=messages)
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(module, "chat_completion", fake)
    return seen


@pytest.mark.parametrize("locale", list(LANGUAGES))
def test_landing_chat_names_the_language_last(monkeypatch, locale):
    monkeypatch.setattr(chatbot.settings, "public_chatbot_enabled", True)
    monkeypatch.setattr(chatbot, "is_configured", lambda: True)

    async def allowed():
        return True

    monkeypatch.setattr(chatbot, "spend_shared_ai", allowed)
    seen = _capture(monkeypatch, chatbot, "**Oi**")
    assert asyncio.run(chatbot.answer_question("Quanto custa?", None, locale)) == ("Oi", "ai")
    assert seen["system"].endswith(house_style(locale))
    assert LANGUAGES[locale] in seen["system"]


def test_assistant_gets_the_facts_and_hides_provider_errors(monkeypatch):
    monkeypatch.setattr(ai_assistant, "is_configured", lambda: True)
    seen = _capture(monkeypatch, ai_assistant, "**Ligue** para a Ana")
    assert (
        asyncio.run(ai_assistant.chat("E agora?", "pt", facts="Open deals: 3"))
        == "Ligue para a Ana"
    )
    assert "Open deals: 3" in seen["system"]
    _capture(monkeypatch, ai_assistant, LLMError("401 secret detail"))
    reply = asyncio.run(ai_assistant.chat("E agora?", "pt-BR"))
    assert "secret" not in reply and "Tente de novo" in reply


def test_assistant_without_ai_answers_in_the_page_language(admin_client, monkeypatch):
    monkeypatch.setattr(ai_assistant, "is_configured", lambda: False)
    for locale, word in (("pt", "desligada"), ("it", "spenta"), ("en", "switched off")):
        r = admin_client.post("/api/assistant/chat", json={"message": "oi", "locale": locale})
        assert word in r.json()["reply"]


def test_assistant_reads_this_company_only(admin_client, monkeypatch):
    monkeypatch.setattr(ai_assistant, "is_configured", lambda: True)
    seen = _capture(monkeypatch, ai_assistant, "ok")
    made = admin_client.post("/api/deals", json={"title": "Alvorada 77", "value": 1200})
    assert made.status_code == 201, made.text
    won = admin_client.post("/api/deals", json={"title": "Ganho 78", "value": 500, "stage": "won"})
    assert won.status_code == 201, won.text
    r = admin_client.post("/api/assistant/chat", json={"message": "oi", "locale": "pt"})
    assert r.status_code == 200, r.text
    assert "Won this month: " in seen["system"] and "Won this month: nothing" not in seen["system"]
    assert "Alvorada 77 | 1200 EUR" in seen["system"]


def test_assistant_reads_the_demo_in_its_language(client, monkeypatch):
    monkeypatch.setattr("app.demo.demo_open", lambda: True)
    monkeypatch.setattr(ai_assistant, "is_configured", lambda: True)
    seen = _capture(monkeypatch, ai_assistant, "ok")
    assert client.post("/api/auth/demo", json={"locale": "pt"}).status_code == 200
    r = client.post("/api/assistant/chat", json={"message": "oi", "locale": "pt"})
    assert r.status_code == 200, r.text
    assert "Campanha de vitrine | 27500 EUR" in seen["system"]
    assert "Elena Vogel, Helvetia Glass" in seen["system"]
    assert "chase on" in seen["system"] and "LATE" in seen["system"]
