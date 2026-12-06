"""Past-time questions that came back "answered" with no answer (dogfooding, 6 Dec 2026): "Where did I work in 2024?"
with "I worked at Infosys for three years." (said in 2025) stored returned status CONSISTENT and answer None."""
from datetime import datetime, timezone

import pytest

from backend import settings
from backend.brain.features.as_of import effective_time
from backend.brain.memory.recall_engine import RecallEngine


@pytest.fixture
def durations(monkeypatch):
    """recall.as_of.durations ships off (fresh as-of set 7 added a wrong answer: amendment 14)."""
    real = settings.get
    monkeypatch.setattr(settings, "get", lambda path, default=None: (
        {"enabled": True, "durations": True} if path == "recall.as_of" else real(path, default)))


def ts(y, m=6, d=1):
    return datetime(y, m, d, 12, tzinfo=timezone.utc).timestamp()


def year_of(content, said=ts(2025, 10, 1)):
    return datetime.fromtimestamp(effective_time({"timestamp": said, "content": content}), tz=timezone.utc).year


def test_a_duration_back_from_the_message_is_when_the_fact_began(durations):
    assert year_of("I worked at Infosys for three years.") == 2022
    assert year_of("been at stripe for the past 2 years") == 2023
    assert year_of("moved here two years ago") == 2023
    assert year_of("me and Mateo have been together 6 months") == 2025  # April 2025
    assert year_of("I'll be in Goa for two weeks") == 2025               # the future: unchanged
    assert year_of("started at Zoho") == 2025


def _mem(i, content, year, answer, margin=1.0, **extra):
    return {"id": i, "content": content, "timestamp": ts(year), "answer": answer, "answer_margin": margin,
            "_answer_ok": True, **extra}


def test_an_update_outdates_only_from_when_it_was_said():
    japanese = _mem(1, "started learning japanese in lockdown", 2020, "japanese", -1.2)
    korean = _mem(2, "gave up on japanese, switching to korean", 2023, "korean", 1.5, update_of=1)
    final = [korean, japanese]
    asked_2021 = {"at": ts(2021, 12, 31), "phrase": "in 2021"}
    assert RecallEngine._best_answer(final, final, "Which language was I studying in 2021?", asked_2021)["text"] == "japanese"
    asked_2024 = {"at": ts(2024, 12, 31), "phrase": "in 2024"}
    assert RecallEngine._best_answer(final, final, "Which language was I studying in 2024?", asked_2024)["text"] == "korean"
    assert RecallEngine._best_answer(final, final, "Which language am I studying?")["text"] == "korean"


def test_a_duration_memory_answers_inside_its_span(durations):
    infosys = _mem(1, "I worked at Infosys for three years.", 2025, "Infosys")
    asked = {"at": ts(2024, 12, 31), "phrase": "in 2024"}
    assert RecallEngine._best_answer([infosys], [infosys], "Where did I work in 2024?", asked)["text"] == "Infosys"


def test_no_answer_before_the_time_is_no_answer():
    revolut = _mem(1, "Moved all my money over to Revolut", 2021, "Revolut")
    asked = {"at": ts(2019, 12, 31), "phrase": "in 2019"}
    assert RecallEngine._best_answer([revolut], [revolut], "What bank was I using in 2019?", asked) is None


def test_durations_ship_off():
    assert year_of("I worked at Infosys for three years.") == 2025
