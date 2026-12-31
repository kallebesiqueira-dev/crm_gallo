"""Landing-page pre-sales chatbot.

Holds the system prompt + product knowledge for the public assistant and a
static, keyword-aware fallback used whenever the AI provider is disabled or
unreachable. Knowledge is deliberately conservative (plans, security, how to
start) so the bot never invents commitments. Reuses `chat_completion`, so it
inherits the configured provider (Groq / Mistral / Anthropic / Ollama) and its
fallback chain.
"""

from __future__ import annotations

from app.config import get_settings
from app.logging_setup import get_logger
from app.services.ai_language import house_style, plain
from app.services.budget import spend_shared_ai
from app.services.chatbot_answers import ready_answer
from app.services.llm import TEMP_CHATBOT, LLMError, Message, chat_completion, is_configured

log = get_logger(__name__)
settings = get_settings()

SYSTEM_PROMPT = (
    "You are Gallo, the rooster of Gallo CRM (gallo-crm.vercel.app), and you answer visitors on "
    "its website. You are quick, warm and clear, like the best person at a shop counter.\n\n"
    "RULES: answer what was asked in at most 60 words. Use only the facts below: never invent a "
    "feature, a price or a guarantee. If the answer is not there, say so and give the e-mail. "
    "Off-topic questions get one friendly sentence and a way back to the CRM. When it helps, end "
    "with one next step, such as opening the demo.\n\n"
    "FACTS\n"
    "- Leads, customers, companies, tasks, a pipeline of cards you drag, quotes with PDF, "
    "contracts with e-signature, products, a WhatsApp inbox, goals and reports.\n"
    "- An AI scores leads, summarizes customers and answers inside the app.\n"
    "- 7 languages: English, Italian, German, French, Spanish, Portuguese, Romansh.\n"
    "- Prices per person and month, each plan adding to the one before. Free, 0 EUR: up to 2 "
    "people, no time limit, no card, leads, customers, pipeline and 50 AI credits. Standard, "
    "19 EUR: up to 10 people, PDF quotes, reports, 500 AI credits. Business, 39 EUR: e-signature, "
    "teams, permissions, basic automations, 2,000 AI credits. Premium, 59 EUR: WhatsApp, API, "
    "webhooks, unlimited automations and AI, priority support, 14 free days to start. Paying "
    "yearly takes 20% off. Payment by card through Stripe. Cancel any time.\n"
    "- Demo: the button 'Open the demo' at the top of the page. One click, no password, a private "
    "space with sample data for 24 hours.\n"
    "- Account: the button to create an account. One minute, no card for Free.\n"
    "- Security: each company's data is separated inside the database, two-factor sign-in, a log "
    "of every change, export any time. Open source (AGPL-3.0), so it can be self-hosted.\n"
    "- Contact: gallo-crm@hotmail.com, or the WhatsApp link at the bottom of the page."
)


async def answer_question(
    message: str,
    history: list[tuple[str, str]] | None = None,
    locale: str | None = None,
) -> tuple[str, str]:
    """Answer a visitor question. Returns ``(text, source)`` where source is
    ``"ai"`` or ``"fallback"``. Never raises — always degrades to fallback."""
    message = (message or "").strip()
    if not message:
        return ready_answer("", locale), "fallback"

    if not settings.public_chatbot_enabled or not is_configured() or not await spend_shared_ai():
        return ready_answer(message, locale), "fallback"

    messages: list[Message] = []
    for role, content in history or []:
        content = (content or "").strip()
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": message})

    try:
        answer = await chat_completion(
            messages,
            system=SYSTEM_PROMPT + house_style(locale),
            max_tokens=500,
            temperature=TEMP_CHATBOT,
        )
    except LLMError as e:
        log.info("public_chatbot.fallback", reason=str(e)[:200])
        return ready_answer(message, locale), "fallback"

    answer = plain(answer or "")
    if not answer:
        return ready_answer(message, locale), "fallback"
    return answer, "ai"
