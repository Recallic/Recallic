"""recall.as_of: which questions ask about a past time, and when a memory's fact began."""
from datetime import datetime, timezone

import pytest

from backend.brain.features.as_of import effective_time, parse, without_time

NOW = datetime(2026, 12, 3, tzinfo=timezone.utc).timestamp()


def ts(y, m, d=1):
    return datetime(y, m, d, tzinfo=timezone.utc).timestamp()


@pytest.mark.parametrize("q, kind", [
    ("Where did I work in 2024?", "at"), ("Where did I live in March 2023?", "at"),
    ("Which gym was I going to as of mid 2023?", "at"), ("Where did I live before August 11, 2023?", "at"),
    ("Who was my manager before Arjun?", "before"), ("Where did I use to work?", "previous"),
    ("Who was my previous manager?", "previous"),
])
def test_past_questions_parse(q, kind):
    assert kind in parse(q, NOW)


@pytest.mark.parametrize("q", [
    "Where do I work?", "What do I use to clean it?",           # present tense; "use to" as in "use it to"
    "What did Mel paint in July 2023?",                          # someone else's event, not the user's state
    "Where do I work in 2026?",                                  # the current year is now: newest value
])
def test_other_questions_do_not(q):
    assert parse(q, NOW) is None


def test_reader_reads_the_question_without_its_time():
    assert without_time("Where did I work in 2024?", parse("Where did I work in 2024?", NOW)) == "Where did I work?"
    assert without_time("Who was my previous manager?", parse("Who was my previous manager?", NOW)) == "Who was my manager?"


def test_valid_time_from_the_message():
    said = ts(2024, 6, 20)
    assert effective_time({"content": "Since March I've been living in Lisbon", "timestamp": said}) == ts(2024, 3)
    assert effective_time({"content": "since November we are in Goa", "timestamp": ts(2025, 3, 1)}) == ts(2024, 11)
    assert effective_time({"content": "I live in Pune", "timestamp": said}) == said


def test_change_values_and_past_statements(monkeypatch):
    from backend.brain.features import facts
    monkeypatch.setattr(facts, "_change_verbs_enabled", lambda: True)
    assert facts.change_values("I joined Zoho last week!") == {"zoho"}
    assert facts.change_values("I joined a gym near the office.") == set()          # not a name
    assert ("employer", "Infosys") in [(t["relation"], t["value"]) for t in
                                       facts.extract_triads("I've been working at Infosys for three years.")]
    assert "employer" not in [t["relation"] for t in facts.extract_triads("I worked at Starbucks in college.")]  # past
    assert facts.says_in_past("I worked at Starbucks in college, fun days.", "Starbucks")
    assert facts.says_in_past("we used to live in Delhi", "Delhi")
    assert not facts.says_in_past("I work at Google as a designer.", "Google")
