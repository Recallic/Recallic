"""recall.as_of.future_starts / relative_starts: start dates said relative to the message."""
import re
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


def test_defaults():  # both on since 9 Dec 2026 (held-out sets 8 and 9)
    assert start("I'm joining them on March 3.", "2025-01-20") == "2025-03-03"
    assert start("joined Zomato last week", "2024-03-04") == "2024-02-26"


def test_pending_now(starts_on):
    now = said("2026-12-09")
    plan = {"content": "Accepted the Atlassian offer! I start there in three weeks.", "timestamp": said("2026-12-07")}
    old = {"content": "I work at Accenture.", "timestamp": said("2025-11-01")}
    assert as_of.pending_now("Where do I work?", [old, plan], now)["at"] == now
    assert as_of.pending_now("Which company am I joining?", [old, plan], now) is None    # asks about the plan
    assert as_of.pending_now("Where do I work?", [old], now) is None                    # nothing pending
    assert as_of.without_time("Where do I work?", {"at": now, "phrase": ""}) == "Where do I work?"


# set 9 development (9 Dec 2026): phrasings set 8 missed
@pytest.mark.parametrize("text, day, expected", [
    ("membership kicks in on the 1st of April, finishing March at the old gym", "2022-02-27", "2022-04-01"),
    ("signed today! start date is May 2nd", "2023-02-10", "2023-05-02"),
    ("the lease on the new flat starts about three months from now", "2022-09-20", "2022-12-20"),
    ("dealer says delivery in roughly 6 months", "2019-10-12", "2020-04-12"),
    ("from the first day of next quarter I'm officially Head of Payments", "2025-02-14", "2025-04-01"),
    ("found a flat in Lekki, moving end of next month", "2018-05-10", "2018-06-30"),
    ("going to the Singapore office, but not until next September", "2018-09-01", "2019-09-01"),
    ("the new pricing takes effect at the start of next year", "2024-11-02", "2025-01-01"),
])
def test_future_starts_more(starts_on, text, day, expected):
    assert start(text, day) == expected


@pytest.mark.parametrize("text, day, expected", [
    ("moved to Wellington three months ago, still getting used to the wind", "2023-06-14", "2023-03-14"),
    ("switched to a Pixel 8 back in December, never going back", "2024-03-01", "2023-12-01"),
    ("got promoted to staff nurse back in june!!", "2021-09-09", "2021-06-01"),
    ("since last March my manager has been Oyelaran", "2025-02-10", "2024-03-01"),
    ("can't believe it's been 6 months at Ondrava Systems already", "2024-10-02", "2024-04-02"),
    ("almost two years since I left Montevideo for Buenos Aires", "2019-11-03", "2017-11-03"),
])
def test_relative_starts_more(starts_on, text, day, expected):
    assert start(text, day)[:7] == expected[:7]


@pytest.mark.parametrize("text, day", [
    ("stuck at the office until 9 tonight, release day", "2022-03-10"),
    ("was gonna switch to Vodafone next month but they botched the port so nah", "2024-03-19"),
    ("got the job, starting in August after graduation", "2023-04-02"),   # future, not "last August"
])
def test_not_backdated(starts_on, text, day):
    assert start(text, day) >= day


# questions that name a relative time (9 Dec 2026: "Where did I live two months ago?" was declined)
NOW = said("2026-12-09")


@pytest.mark.parametrize("q, at", [
    ("Where did I live two months ago?", "2026-10-09"),
    ("Who was my manager last month?", "2026-11-30"),
    ("What car did I drive a few weeks back?", "2026-11-18"),
    ("Where did I live last March?", "2026-03-31"),
    ("Where did I work in March?", "2026-03-31"),
    ("Where did I work 2 years ago?", "2024-12-09"),
])
def test_relative_questions(q, at):
    p = as_of.parse(q, NOW)
    assert datetime.fromtimestamp(p["at"], tz=settings.tz()).strftime("%Y-%m-%d") == at
    assert as_of.without_time(q, p).count(" ") <= 4


@pytest.mark.parametrize("q", ["Where will I live in March?", "Where do I work in December?", "What did Mel do two months ago?",
                               "Where do I work?"])
def test_not_relative_questions(q):
    assert as_of.parse(q, NOW) is None


# Fix A (10 Dec 2026, eval/results/as_of/reader_fixes): a full date in the question is that day
@pytest.mark.parametrize("q, at", [
    ("Where was I working on 20 May 2022?", "2022-05-20"),
    ("Who was my manager on 1 November 2017?", "2017-11-01"),
    ("Where did I live on the 3rd of June 2021?", "2021-06-03"),
    ("Where was I working as of May 20, 2022?", "2022-05-20"),
    ("Which gym was I going to on February 20th, 2019?", "2019-02-20"),
])
def test_date_questions(q, at):
    p = as_of.parse(q, NOW)
    assert datetime.fromtimestamp(p["at"], tz=settings.tz()).strftime("%Y-%m-%d") == at
    assert not re.search(r"\d", as_of.without_time(q, p))  # the reader gets the question without the date


@pytest.mark.parametrize("q", ["Where was I working on 31 February 2022?", "Where will I work on 20 May 2030?",
                               "Where was Mireille working on 20 May 2022?"])
def test_not_date_questions(q):
    assert as_of.parse(q, NOW) is None


# Fix B (recall.as_of.dated_changes): which later messages count as a dated change of the user's situation
def mem(text, day):
    return {"content": text, "timestamp": said(day)}


@pytest.mark.parametrize("text, day", [
    ("Signed with Razorpay, start date is next week", "2022-06-01"),
    ("joined Zomato last week", "2024-03-04"),
    ("Moving to Dublin in about three months", "2020-09-10"),
])
def test_dated_change(starts_on, text, day):
    assert as_of.dated_change(mem(text, day))


@pytest.mark.parametrize("text, day", [
    ("I worked at Infosys for three years", "2024-03-04"),        # a duration, not a change
    ("I work at Infosys", "2024-03-04"),
])
def test_not_dated_change(starts_on, text, day):
    assert not as_of.dated_change(mem(text, day))


@pytest.mark.parametrize("text, q, ok", [
    ("my wife Mireille starts at Holloway & Strand next month, so happy for her", "Where was I working?", False),
    ("my friend mateo switched to android last month and won't stop bragging", "What phone did I have?", False),
    ("my contract renews from april, same role, small raise", "Where did I work?", False),
    ("our office moves to the new building next quarter, same company", "Where was I working?", False),
    ("from next Monday my manager is Tomasz", "Who was my manager?", True),
    ("Signed with Razorpay, start date is next week", "Where was I working?", True),
])
def test_change_for_user(text, q, ok):
    assert as_of.change_for_user({"content": text}, q) is ok


def test_cancelled_before_start(starts_on):
    plan = dict(mem("transfer to amsterdam approved! takes effect 1 september", "2023-06-10"), answer="amsterdam")
    cancel = mem("amsterdam transfer got cancelled, staying in dublin", "2023-07-20")
    unrelated = mem("cancelled my gym membership", "2023-07-20")
    assert as_of.cancelled_before_start(plan, [plan, cancel])
    assert not as_of.cancelled_before_start(plan, [plan, unrelated])


@pytest.mark.parametrize("q, at", [
    ("Who was my manager in early 2023?", "2023-04-30"),
    ("Where did I live in mid-2022?", "2022-06-30"),
    ("Where did I live in late 2021?", "2021-12-31"),
    ("Where did I work in 2020?", "2020-12-31"),
])
def test_part_of_year(q, at):
    p = as_of.parse(q, NOW)
    assert datetime.fromtimestamp(p["at"], tz=settings.tz()).strftime("%Y-%m-%d") == at


def test_names_earlier_value(starts_on):
    old = mem("Joined Stripe as a support engineer", "2022-01-10")
    change = mem("Left Stripe for Plaid, start date is next week", "2025-02-03")
    assert as_of.names_earlier_value(dict(change, answer="Left Stripe"), [old, change])
    assert not as_of.names_earlier_value(dict(change, answer="Plaid"), [old, change])


# recall.as_of.corrections (10 Dec 2026, eval/results/as_of/corrections)
@pytest.mark.parametrize("text", [
    "oops earlier i said Kestrel, autocorrect 🤦 it's Kessel Insurance, always has been",
    "wait i misspoke before, we live in Monterrey, not guadalajara",
    "sorry i meant IIM Kozhikode, not indore",
    "ignore what i said about the car, it's actually a Ford Fiesta",
    "correction, my manager is Chen Mei-hua, not Lin Yu-ting",
    "wait no, it was GTBank all along, Zenith is my wife's account",
])
def test_says_correction(text):
    assert as_of.says_correction(text)


@pytest.mark.parametrize("text", ["I meant to call you yesterday", "Left Stripe for Plaid, start date is next week",
                                  "I knew it all along", "she always has been kind to me",
                                  "we need a course correction on the roadmap"])
def test_not_correction(text):
    assert not as_of.says_correction(text)


@pytest.fixture
def corrections_on(monkeypatch):
    cfg = dict(settings.get("recall.as_of", {}) or {}, future_starts=True, relative_starts=True, corrections=True)
    real = settings.get
    monkeypatch.setattr(settings, "get", lambda key, default=None: cfg if key == "recall.as_of" else real(key, default))


def test_corrections_pair(corrections_on):
    old = dict(mem("i bank with Zenith Bank, the app is ok", "2022-02-10"), answer="Zenith Bank")
    chat = dict(mem("how long to soak beans for moi moi", "2022-02-25"), answer="how long")
    fix = dict(mem("wait no, it was GTBank all along, Zenith is my wife's account. sorry", "2022-03-15"), answer="GTBank")
    assert as_of.corrections([old, chat, fix]) == {id(old): fix}
    assert not as_of.repeats_mistake(fix, old)
    assert as_of.repeats_mistake(dict(fix, answer="Zenith"), old)


def test_corrections_off_by_default(starts_on):
    old = dict(mem("i bank with Zenith Bank", "2022-02-10"), answer="Zenith Bank")
    fix = dict(mem("wait no, it was GTBank all along", "2022-03-15"), answer="GTBank")
    assert as_of.corrections([old, fix]) == {}


# corrections v2 (10 Dec 2026, eval/results/as_of/corrections/v2): wordings from set 11, dated changes excluded
@pytest.mark.parametrize("text", [
    "scratch that about the mazda. it's a Kia Cerato",
    "my mistake earlier, Priyanka is the skip-level. the person i actually report to is Tomás Herrera",
    "not GTBank, Zenith. salary account is zenith",
    "i mixed up the names, the gym i joined is Forge Fitness",
    "it's Dr. Sandberg, it's been Sandberg the whole time",
    "brain fart earlier, i work at Gojek not grab",
    "earlier i told you Bocconi but it's Politecnico",
])
def test_says_correction_v2(text):
    assert as_of.says_correction(text)


@pytest.mark.parametrize("text", ["not bad, the gym was empty today", "Not today, maybe tomorrow",
                                  "i was nervous the whole time", "we mixed the paint colours"])
def test_not_correction_v2(text):
    assert not as_of.says_correction(text)


@pytest.mark.parametrize("text, day", [
    ("turns out i was wrong about bogotá being forever lol, moved to Medellín last week", "2023-03-10"),
    ("correction to my org chart notes: Hiroshi moved to the osaka office, my manager is Yuki Mori since monday",
     "2024-06-12"),
])
def test_dated_change_is_not_correction(corrections_on, text, day):
    assert as_of.says_correction(text) and not as_of.is_correction(mem(text, day))


def test_is_correction(corrections_on):
    assert as_of.is_correction(mem("i misspoke last month, the flat is in Braga. no idea why i typed porto", "2022-02-14"))


def test_dated_change_corrects_nothing(corrections_on):
    old = dict(mem("my manager is Hiroshi Tanaka", "2024-05-02"), answer="Hiroshi Tanaka")
    new = dict(mem("correction to my org chart notes: Hiroshi moved to the osaka office, my manager is Yuki Mori "
                   "since monday", "2024-06-12"), answer="Yuki Mori")
    assert as_of.corrections([old, new]) == {}


@pytest.mark.parametrize("answer, corrected, expected", [
    ("Bocconi but it's Politecnico", "starting my masters at Bocconi next week", "Politecnico"),
    ("Kessel Insurance", "i work at Kestrel Insurance", "Kessel Insurance"),
    ("Forge Fitness", "signed up at Iron Temple near the office", "Forge Fitness"),
])
def test_drop_mistake(answer, corrected, expected):
    assert as_of.drop_mistake(answer, {"content": corrected}) == expected
