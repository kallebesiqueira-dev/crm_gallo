"""A Groq key alone is enough to switch the AI on."""

import pytest

from app.config import Settings
from app.services import llm


def test_blank_settings_keep_the_defaults(monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", "")
    monkeypatch.setenv("LLM_MODEL", " ")
    settings = Settings()
    assert settings.llm_base_url == "https://api.groq.com/openai/v1"
    assert settings.llm_model == "openai/gpt-oss-120b"


@pytest.mark.parametrize(
    ("model", "limits"),
    [
        ("openai/gpt-oss-120b", {"max_tokens": 1200, "reasoning_effort": "low"}),
        ("mistral-small-latest", {"max_tokens": 500}),
    ],
)
def test_thinking_models_get_room_to_answer(monkeypatch, model, limits):
    monkeypatch.setattr(llm.settings, "llm_model", model)
    assert llm._openai_limits(500) == limits
