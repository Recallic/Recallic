"""
"As of" questions (recall.as_of, off by default; prototype 3 Dec 2026): when a question asks about a past time, the
truth engine keeps the value that was true then instead of the newest one.

    parse("Where did I work in 2024?", now)          -> {"at": end of 2024, "phrase": "in 2024"}
    parse("Where did I live in March 2023?", now)    -> {"at": end of March 2023, ...}
    parse("Who was my manager last year?", now)      -> {"at": end of last year, ...}
    parse("Where did I work 2 years ago?", now)      -> {"at": now - 2 years, ...}
    parse("Where did I work before Zoho?", now)      -> {"before": "Zoho", ...}
    parse("Where did I use to work?", now)           -> {"previous": True, ...}   the value before the current one
    parse("Where do I work?", now)                   -> None

"at" is the moment the question asks about: a value counts if it was stated at or before it. For a period (a year,
a month) the END of the period is used, so "in 2024" finds what was true during 2024 even if it was first said in
2023 and changed in 2025 (a change during the period itself is ambiguous; the later value of the period wins).
Rules only, no model; questions whose time is not one of these forms are left alone (the newest value wins).
"""
import calendar
import re
from datetime import datetime, timedelta

from backend import settings

_MONTHS = {m.lower(): i for i, m in enumerate(calendar.month_name) if m}
_MONTHS.update({m.lower(): i for i, m in enumerate(calendar.month_abbr) if m})
_MONTH = r"(?P<month>" + "|".join(sorted(_MONTHS, key=len, reverse=True)) + r")\.?"
_YEAR = r"(?P<year>(?:19|20)\d{2})"
_PAST = re.compile(r"\b(?:was|were|did|had|used\s+to|back\s+then|previously|formerly)\b", re.I)

_FORMS = [
    ("month_year", re.compile(rf"\b(?:in|during|by|around|back\s+in|as\s+of)\s+(?:early\s+|late\s+|mid-?\s*)?{_MONTH}\s*,?\s+{_YEAR}\b", re.I)),
    ("year", re.compile(rf"\b(?:in|during|by|around|back\s+in|as\s+of|throughout)\s+(?:early\s+|late\s+|mid-?\s*)?{_YEAR}\b", re.I)),
    ("last_year", re.compile(r"\b(?:last|previous)\s+year\b", re.I)),
    ("years_ago", re.compile(r"\b(?P<n>\d+|a|one|two|three|four|five)\s+years?\s+ago\b", re.I)),
    ("previous", re.compile(r"\b(?:used\s+to|did\b[^?]*?\buse\s+to|previously|formerly|my\s+(?:previous|former|old|last|earlier)\s+\w+|"
                            r"the\s+(?:previous|former)\s+\w+|before\s+that|originally)\b", re.I)),
    ("before_date", re.compile(rf"\bbefore\s+{_MONTH}\s+(?P<day>\d{{1,2}})(?:st|nd|rd|th)?\s*,?\s+{_YEAR}\b", re.I)),
    ("before", re.compile(r"\bbefore\s+(?:I\s+(?:joined|moved\s+to|started\s+at|switched\s+to)\s+|joining\s+|moving\s+to\s+)?"
                          r"(?P<value>[A-Z][\w&.-]*(?:\s+[A-Z][\w&.-]*){0,3})")),
]
_WORDS = {"a": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5}


def _end_of_year(y):
    return datetime(y, 12, 31, 23, 59, 59, tzinfo=settings.tz()).timestamp()


def _end_of_month(y, m):
    return datetime(y, m, calendar.monthrange(y, m)[1], 23, 59, 59, tzinfo=settings.tz()).timestamp()


_FIRST_PERSON = re.compile(r"\b(?:i|my|me|mine|i'm|i've|i'd|we|our|us)\b", re.I)


def parse(query, now=None):
    q = str(query or "")
    if not _FIRST_PERSON.search(q):
        return None  # "What did Mel paint in July 2023?" is an event question about someone else, not the user's state
    now_dt = datetime.fromtimestamp(now, tz=settings.tz()) if now else datetime.now(settings.tz())
    for kind, rx in _FORMS:
        m = rx.search(q)
        if not m:
            continue
        if kind == "before_date":
            month = _MONTHS[m.group("month").lower().rstrip(".")]
            at = datetime(int(m.group("year")), month, int(m.group("day")), tzinfo=settings.tz()).timestamp() - 1
            return {"at": at, "phrase": m.group(0)} if at < now_dt.timestamp() else None
        if kind == "before":
            return {"before": m.group("value").rstrip(".?!,"), "phrase": m.group(0)}
        if kind == "previous":
            return {"previous": True, "phrase": m.group(0)}
        if kind == "month_year":
            at = _end_of_month(int(m.group("year")), _MONTHS[m.group("month").lower().rstrip(".")])
        elif kind == "year":
            at = _end_of_year(int(m.group("year")))
        elif kind == "last_year":
            at = _end_of_year(now_dt.year - 1)
        else:
            n = int(m.group("n")) if m.group("n").isdigit() else _WORDS[m.group("n").lower()]
            at = (now_dt - timedelta(days=365 * n)).timestamp()
        if at >= now_dt.timestamp():
            return None  # "in 2026" asked in 2026: that is now, the newest value already answers it
        return {"at": at, "phrase": m.group(0)}
    return None


def without_time(query, parsed):
    """The question without its time phrase, for the reader ("Where did I work in 2024?" -> "Where did I work?")."""
    if not parsed:
        return query
    if parsed.get("previous"):  # keep the noun: "my previous manager" -> "my manager", "use to work" -> "work"
        out = re.sub(r"\b(?:used?\s+to|previously|formerly|originally|before\s+that|previous|former|old|last|earlier)\b\s*",
                     "", str(query), flags=re.I)
        out = re.sub(r"\s{2,}", " ", out).strip()
        return re.sub(r"\s+([?.!,])", r"\1", out)
    out = re.sub(r"\s{2,}", " ", str(query).replace(parsed["phrase"], " ")).strip()
    return re.sub(r"\s+([?.!,])", r"\1", out)


def asks_past(query):
    return bool(_PAST.search(str(query or "")))


# Valid time: "Since March I've been living in Lisbon" said on 20 June 2024 has been true since March 2024, not since
# the day it was said. effective_time() is when a memory's fact began: the start date the message itself names
# ("since March", "since 2022", "from April", "starting January"), when that is before the message; otherwise the
# time it was said.
_SINCE = re.compile(rf"\b(?:since|from|starting(?:\s+in)?|as\s+of)\s+(?:early\s+|late\s+|mid-?\s*)?"
                    rf"(?:{_MONTH}(?:\s*,?\s+{_YEAR})?|(?P<year_only>(?:19|20)\d{{2}}))\b", re.I)


# A duration back from the message: "I worked at Infosys for three years", "been together 6 months", "moved here two
# years ago" were true that long before they were said (dogfooding 6 Dec 2026: the Infosys memory, said in 2025, did not
# answer "Where did I work in 2024?"). Past tense or "ago" only: "I'll be in Goa for two weeks" is the future.
_NUM = r"(?P<n>\d+|a|an|one|two|three|four|five|six|seven|eight|nine|ten|twelve)"
_UNIT = r"(?P<unit>years?|yrs?|months?|weeks?)"
_DURATIONS = [
    re.compile(rf"\b(?:was|were|worked|lived|studied|stayed|been|had|did|used|spent|dated|played|taught|ran|owned|drove)\b"
               rf"[^.!?]{{0,60}}?\bfor\s+(?:the\s+(?:past|last)\s+|about\s+|almost\s+|over\s+|nearly\s+)?{_NUM}\s+{_UNIT}\b",
               re.I),
    re.compile(rf"\bbeen\s+together\s+(?:for\s+)?{_NUM}\s+{_UNIT}\b", re.I),
    re.compile(rf"\b{_NUM}\s+{_UNIT}\s+ago\b", re.I),
]
_NUM_WORDS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
              "eight": 8, "nine": 9, "ten": 10, "twelve": 12}
_UNIT_SECONDS = {"y": 365.25 * 86400, "m": 30.44 * 86400, "w": 7 * 86400}


def _duration_start(text, said):
    """The earliest start a duration in the text names, or None."""
    starts = []
    for pattern in _DURATIONS:
        for m in pattern.finditer(text):
            n = m.group("n")
            count = int(n) if n.isdigit() else _NUM_WORDS[n.lower()]
            starts.append(said - count * _UNIT_SECONDS[m.group("unit")[0].lower()])
    return min(starts) if starts else None


def effective_time(memory):
    said = float(memory.get("timestamp") or 0.0)
    text = str(memory.get("content") or "")
    if not said:
        return said
    if (settings.get("recall.as_of", {}) or {}).get("durations", True):
        start = _duration_start(text, said)
        if start is not None:
            return min(said, start)
    m = _SINCE.search(text)
    if not m:
        return said
    said_dt = datetime.fromtimestamp(said, tz=settings.tz())
    explicit = m.group("year") or m.group("year_only")
    year = int(explicit) if explicit else said_dt.year
    month = _MONTHS[m.group("month").lower().rstrip(".")] if m.group("month") else 1
    start = datetime(year, month, 1, tzinfo=settings.tz())
    if not explicit and start > said_dt:
        start = datetime(year - 1, month, 1, tzinfo=settings.tz())  # "since November", said in March: last November
    return min(said, start.timestamp())
