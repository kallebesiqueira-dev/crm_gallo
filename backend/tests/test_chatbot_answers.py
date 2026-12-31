import json
from pathlib import Path

import pytest

from app.services.chatbot_answers import _ANSWERS, _TOPICS, ready_answer

MESSAGES = Path(__file__).parents[2] / "frontend" / "messages"


def test_every_language_has_every_topic():
    topics = {t for t, _ in _TOPICS} | {"default"}
    assert all(set(a) == topics for a in _ANSWERS.values())


@pytest.mark.skipif(not MESSAGES.exists(), reason="API image, without the frontend")
@pytest.mark.parametrize("locale", sorted(_ANSWERS))
def test_ready_made_questions_get_their_own_answer(locale):
    chat = json.loads((MESSAGES / f"{locale}.json").read_text())["chatbot"]
    for key, topic in (("suggest1", "plans"), ("suggest2", "security"), ("suggest3", "start")):
        assert ready_answer(chat[key], locale) == _ANSWERS[locale][topic], chat[key]


def test_unknown_question_and_language():
    assert ready_answer("???", "xx") == _ANSWERS["en"]["default"]
