"""recall.as_of.future_starts / relative_starts: start dates said relative to the message."""
from datetime import datetime

import pytest

from backend import settings
from backend.brain.features import as_of


@pytest.fixture
def starts_on(monkeypatch):
    cfg = dict(settings.get("recall.as_of", {}) or {}, future_starts=True, relative_starts=True)
    real = settings.get
    monkeypatch.setattr(settings, "get", lambda key, default=None: cfg if key == "recall.as_of" else real(key, default))


def said(day):
    return datetime.fromisoformat(day).replace(hour=12, tzinfo=settings.tz()).timestamp()


def start(text, day):
    return datetime.fromtimestamp(as_of.effective_time({"content": text, "timestamp": said(day)}),
                                  tz=settings.tz()).strftime("%Y-%m-%d")


@pytest.mark.parametrize("text, day, expected", [
    ("Signed the offer from Freshworks!! I'm joining them on March 3.", "2025-01-20", "2025-03-03"),
    ("Moving to Hyderabad next month for the new role.", "2024-05-14", "2024-06-01"),
    ("Reorg news: from next Monday I'll be reporting to Tomasz.", "2024-10-02", "2024-10-07"),
    ("Got into the MSc at Edinburgh, it starts in September 2025!", "2024-11-20", "2025-09-01"),
    ("switching to Gold's Gym from 1 August", "2025-06-20", "2025-08-01"),
    ("Booked a Tata Nexon EV, delivery is in April.", "2024-02-10", "2024-04-01"),
    ("porting my number to Airtel in two weeks", "2024-12-25", "2025-01-08"),
    ("I'm joining on Jan 5", "2024-12-20", "2025-01-05"),                          # next year
])
def test_future_starts(starts_on, text, day, expected):
    assert start(text, day) == expected


@pytest.mark.parametrize("text, day", [
    ("Was supposed to join Swiggy next month but they withdrew the offer :(", "2024-05-05"),   # cancelled
    ("Might move to Pune next year, not sure yet", "2024-05-05"),                              # not decided
    ("moved to munich in april, still unpacking boxes", "2023-05-09"),                        # past
    ("Had a great dinner, see you next week!", "2024-05-05"),                                  # no start of a fact... said
])
def test_not_future_starts(starts_on, text, day):
    assert start(text, day) <= day


@pytest.mark.parametrize("text, day, expected", [
    ("joined Zomato last week, the office is in Gurugram", "2024-03-04", "2024-02-26"),
    ("moved to Bengaluru last month, the commute is crazy", "2023-09-12", "2023-08-01"),
    ("picked up my new Hyundai Creta yesterday!!", "2024-07-01", "2024-06-30"),
    ("switched to learning Japanese last year", "2024-01-15", "2023-01-01"),
    ("I live in Bhopal now. My cousin came to visit last month.", "2023-06-10", "2023-06-10"),  # no change verb
])
def test_relative_starts(starts_on, text, day, expected):
    assert start(text, day) == expected


def test_defaults():  # future_starts on, relative_starts off (9 Dec 2026, held-out set 8)
    assert start("I'm joining them on March 3.", "2025-01-20") == "2025-03-03"
    assert start("joined Zomato last week", "2024-03-04") == "2024-03-04"


def test_pending_now(starts_on):
    now = said("2026-12-09")
    plan = {"content": "Accepted the Atlassian offer! I start there in three weeks.", "timestamp": said("2026-12-07")}
    old = {"content": "I work at Accenture.", "timestamp": said("2025-11-01")}
    assert as_of.pending_now("Where do I work?", [old, plan], now)["at"] == now
    assert as_of.pending_now("Which company am I joining?", [old, plan], now) is None    # asks about the plan
    assert as_of.pending_now("Where do I work?", [old], now) is None                    # nothing pending
    assert as_of.without_time("Where do I work?", {"at": now, "phrase": ""}) == "Where do I work?"
