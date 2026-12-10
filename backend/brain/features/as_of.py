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
_FULL_MONTH = "|".join(m.lower() for m in calendar.month_name if m)
_PAST = re.compile(r"\b(?:was|were|did|had|used\s+to|back\s+then|previously|formerly)\b", re.I)

_FORMS = [
    # a full date: "on 20 May 2022", "on the 3rd of June 2021", "as of May 20, 2022" -> the end of that day
    # (10 Dec 2026: 8 of the 79 diagnosed as-of failures asked "on <day> <month> <year>", read as no time at all)
    ("day", re.compile(rf"\b(?:on|as\s+of)\s+(?:the\s+)?(?P<day>\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?{_MONTH}\s*,?\s+{_YEAR}\b", re.I)),
    ("day", re.compile(rf"\b(?:on|as\s+of)\s+{_MONTH}\s+(?:the\s+)?(?P<day>\d{{1,2}})(?:st|nd|rd|th)?\s*,?\s+{_YEAR}\b", re.I)),
    ("month_year", re.compile(rf"\b(?:in|during|by|around|back\s+in|as\s+of)\s+(?:early\s+|late\s+|mid-?\s*)?{_MONTH}\s*,?\s+{_YEAR}\b", re.I)),
    ("year", re.compile(rf"\b(?:in|during|by|around|back\s+in|as\s+of|throughout)\s+(?:(?P<part>early|late|mid)-?\s*)?{_YEAR}\b", re.I)),
    ("last_year", re.compile(r"\b(?:last|previous)\s+year\b", re.I)),
    # "two months ago", "a few weeks back", "about 3 years ago" (9 Dec 2026: "Where did I live two months ago?" declined)
    ("ago", re.compile(r"\b(?:about\s+|around\s+|roughly\s+|almost\s+|nearly\s+)?(?P<n>\d+|a|an|one|two|three|four|five|six|"
                       r"seven|eight|nine|ten|eleven|twelve|a\s+couple\s+of|a\s+few)\s+(?P<unit>days?|weeks?|months?|years?)"
                       r"\s+(?:ago|back)\b", re.I)),
    ("last_period", re.compile(r"\b(?:last|previous)\s+(?P<per>week|month)\b", re.I)),
    ("last_month_name", re.compile(rf"\blast\s+(?P<mname>{_FULL_MONTH})\b", re.I)),
    ("month_only", re.compile(rf"\b(?:in|during|back\s+in)\s+(?:early\s+|late\s+|mid-?\s*)?(?P<mname>{_FULL_MONTH})\b"
                              r"(?!\s*,?\s*(?:19|20)\d{2})", re.I)),
    ("previous", re.compile(r"\b(?:used\s+to|did\b[^?]*?\buse\s+to|previously|formerly|my\s+(?:previous|former|old|last|earlier)\s+\w+|"
                            r"the\s+(?:previous|former)\s+\w+|before\s+that|originally)\b", re.I)),
    ("before_date", re.compile(rf"\bbefore\s+{_MONTH}\s+(?P<day>\d{{1,2}})(?:st|nd|rd|th)?\s*,?\s+{_YEAR}\b", re.I)),
    ("before", re.compile(r"\bbefore\s+(?:I\s+(?:joined|moved\s+to|started\s+at|switched\s+to)\s+|joining\s+|moving\s+to\s+)?"
                          r"(?P<value>[A-Z][\w&.-]*(?:\s+[A-Z][\w&.-]*){0,3})")),
]
_WORDS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
          "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "a couple of": 2, "a few": 3}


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
        if kind == "day":
            if not (settings.get("recall.as_of", {}) or {}).get("date_questions", True):
                continue
            try:
                at = datetime(int(m.group("year")), _MONTHS[m.group("month").lower().rstrip(".")], int(m.group("day")),
                              23, 59, 59, tzinfo=settings.tz()).timestamp()
            except ValueError:
                continue  # "on 31 February 2022" is not a date
        elif kind == "month_year":
            at = _end_of_month(int(m.group("year")), _MONTHS[m.group("month").lower().rstrip(".")])
        elif kind == "year":
            # "early 2023" is not all of 2023: a change in July must not answer it (10 Dec 2026, as-of set 4
            # "Who was my manager in early 2023?" with a July 2023 reorg). early -> end of April, mid -> end of June.
            part = (m.group("part") or "").lower() if (settings.get("recall.as_of", {}) or {}).get("date_questions", True) else ""
            y = int(m.group("year"))
            at = _end_of_month(y, 4) if part == "early" else _end_of_month(y, 6) if part == "mid" else _end_of_year(y)
        elif kind == "last_year":
            at = _end_of_year(now_dt.year - 1)
        elif kind == "last_period":
            if m.group("per").lower() == "week":
                at = (now_dt - timedelta(days=7)).timestamp()
            else:
                prev = now_dt.replace(day=1) - timedelta(days=1)
                at = _end_of_month(prev.year, prev.month)
        elif kind in ("last_month_name", "month_only"):
            if kind == "month_only" and not _PAST.search(q):
                continue  # "Where will I live in March?" is the future; only "did / was / were" questions look back
            month = _MONTHS[m.group("mname").lower()]
            if month == now_dt.month and kind == "month_only":
                return None  # "in December", asked in December: that is now
            year = now_dt.year - 1 if month >= now_dt.month else now_dt.year
            at = _end_of_month(year, month)
        else:
            n = re.sub(r"\s+", " ", m.group("n").lower())
            n = int(n) if n.isdigit() else _WORDS[n]
            days = {"d": 1, "w": 7, "m": 30.44, "y": 365.25}[m.group("unit")[0].lower()]
            at = (now_dt - timedelta(days=days * n)).timestamp()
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
    if not parsed.get("phrase"):
        return query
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


# Start dates relative to when a message was said (recall.as_of.relative_starts / future_starts, 9 Dec 2026, from a
# reader's question on the dev.to article: "what about a change said before it takes effect?").
#   back:   "joined Zomato last week", "moved to Bengaluru last month", "picked up my new Creta yesterday" -- a change
#           verb followed in the same sentence by the date it happened; the fact began then, not when it was said.
#   future: "I'm joining them on March 3", "moving to Hyderabad next month", "porting to Airtel in two weeks",
#           "from next Monday I'll be reporting to Tomasz" -- a future cue and a date after the message; the fact
#           begins on that date, so until then the earlier value still holds. "Was supposed to join Swiggy next month
#           but they withdrew the offer" is no start at all (cancelled).
# A start applies to the whole memory: "I live in Pune, moving to Chennai next month" counts from next month.
_WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
_PAST_CHANGE = (r"(?:joined|started|moved|relocated|shifted|switched|began|got|bought|picked\s+up|signed\s+up|enrolled|"
                r"transferred|became|married|ported|took\s+up|adopted|"
                # set 9 development: "left Montevideo", "got promoted ... back in june", "upgraded to"
                r"left|quit|promoted|graduated|retired|upgraded|changed|traded)")
_BACK_NUM = r"(?P<n>\d+|a|an|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|a\s+couple\s+of|a\s+few)"
_BACK = re.compile(rf"\b{_PAST_CHANGE}\b[^.!?;\n]{{0,60}}?\b(?P<rel>the\s+day\s+before\s+yesterday|yesterday|last\s+night|"
                   rf"last\s+week|last\s+month|last\s+year|last\s+(?P<lwd>{'|'.join(_WEEKDAYS)})|"
                   rf"(?:about\s+|around\s+|almost\s+|nearly\s+|over\s+|roughly\s+|just\s+over\s+)?{_BACK_NUM}\s+"
                   rf"(?P<unit>days?|weeks?|months?|years?)\s+ago|"
                   rf"(?P<mword>back\s+in|in|last)\s+{_MONTH}(?:\s*,?\s*{_YEAR})?|(?:back\s+)?in\s+(?P<yr>(?:19|20)\d{{2}}))\b",
                   re.I)
# "it's been 6 months at Ondrava already", "almost two years since I left Montevideo for Buenos Aires"
_BEEN_FOR = re.compile(rf"\bbeen\s+(?:almost\s+|about\s+|nearly\s+|over\s+|just\s+over\s+|roughly\s+)?{_BACK_NUM}\s+"
                       rf"(?P<unit>weeks?|months?|years?)\s+(?:now\s+)?(?:at|with|in|since)\b|"
                       rf"\b(?:almost\s+|about\s+|nearly\s+|over\s+|just\s+over\s+)?{_BACK_NUM.replace('?P<n>', '?P<n_b>')}\s+(?P<unit_b>weeks?|months?|years?)"
                       rf"\s+since\s+(?:i|we)\s+{_PAST_CHANGE}\b", re.I)
_BACK_WORDS = dict(_NUM_WORDS, **{"eleven": 11, "a couple of": 2, "a few": 3})
_SINCE_LAST = re.compile(rf"\bsince\s+last\s+{_MONTH}\b", re.I)   # "since last March my manager has been ..."
_SENTENCES = re.compile(r"[^.!?\n]+")
_CANCELLED = re.compile(r"\b(?:supposed\s+to|was\s+going\s+to|were\s+going\s+to|was\s+gonna|were\s+gonna|planned\s+to|cancel+(?:ed|led|s)?|"
                        r"withdr[ae]wn?|fell\s+through|called\s+off|postpon\w*|didn'?t|did\s+not|won'?t|not\s+going|"
                        r"backed\s+out|turned\s+down|declined|might|maybe|thinking\s+(?:of|about)|considering)\b", re.I)
_FUTURE_CUE = re.compile(r"(?:\b(?:will|shall|going\s+to|gonna|joining|moving|shifting|relocating|switching|starting|"
                         r"porting|transferring|reporting|begins?|starts?|start|delivery|due|scheduled|from|effective|"
                         # set 9 development (set 8 misses): "membership kicks in on the 1st of April", "start date is
                         # May 2nd", "first day is the 3rd", "takes effect", "goes live", "not until next September"
                         r"kicks?\s+in|kicking\s+in|start\s+date|first\s+day|takes?\s+effect|taking\s+effect|"
                         r"goes?\s+live|going\s+live|handover|not\s+until)\b|'ll\b)",
                         re.I)
_PERFECT = re.compile(r"\b(?:been|have|has|had|'ve)\b", re.I)
_FWD_NUM = r"(?P<n>\d+|a|an|one|two|three|four|five|six|seven|eight|nine|ten|twelve|a\s+couple\s+of)"
_ROUGHLY = r"(?:(?:about|around|roughly|approximately|approx\.?|maybe|like|just\s+over|just\s+under|under|over|another)\s+)?"
_FUTURE_REL = re.compile(rf"\b(?:(?P<dat>the\s+day\s+after\s+tomorrow)|(?P<tom>tomorrow)|"
                         rf"(?:next|this\s+coming|from|on)\s+(?P<wd>{'|'.join(_WEEKDAYS)})|"
                         rf"next\s+(?P<per>week|month|year)|in\s+{_ROUGHLY}{_FWD_NUM}\s+(?P<unit>days?|weeks?|months?|years?)|"
                         rf"{_ROUGHLY}(?P<n2>\d+|a|an|one|two|three|four|five|six|seven|eight|nine|ten|twelve|a\s+couple\s+of)"
                         rf"\s+(?P<unit2>days?|weeks?|months?|years?)\s+from\s+(?:now|today))\b", re.I)
# "end of next month", "the start of next quarter", "from the first day of next quarter", "by the end of this year"
_EDGE = re.compile(r"\b(?:(?P<edge>end|start|beginning|first\s+day|1st)\s+of\s+)?(?:the\s+)?"
                   r"(?:(?P<which>next|this|coming)\s+)?(?P<per>month|quarter|year)\b", re.I)
_NEXT_MONTH = re.compile(rf"\b(?:next|this\s+coming)\s+{_MONTH}\b", re.I)
_DAY_MONTH = re.compile(rf"\b(?P<day>\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?{_MONTH}(?:\s*,?\s*{_YEAR})?\b", re.I)
_MONTH_DAY = re.compile(rf"\b{_MONTH}\s+(?P<day>\d{{1,2}})(?:st|nd|rd|th)?\b(?:\s*,?\s*{_YEAR})?", re.I)
_MONTH_ONLY = re.compile(rf"\b(?:in|from|starting(?:\s+in)?|by|this|come)\s+(?:early\s+)?{_MONTH}(?:\s*,?\s*{_YEAR})?\b", re.I)
_FWD_WORDS = dict(_NUM_WORDS, **{"a couple of": 2})


def _local(ts):
    return datetime.fromtimestamp(ts, tz=settings.tz())


def _midnight(d):
    return datetime(d.year, d.month, d.day, tzinfo=settings.tz())


def _month_start(year, month, shift=0):
    m = month - 1 + shift
    return datetime(year + m // 12, m % 12 + 1, 1, tzinfo=settings.tz())


def relative_start(text, said):
    """When a fact a past-tense change verb dates relative to the message began ("joined Zomato last week"), or None."""
    text = str(text or "")
    d = _local(said)
    m = next((x for x in _BACK.finditer(text) if not _FUTURE_CUE.search(x.group(0))), None)
    if not m:
        s = _SINCE_LAST.search(text)
        if s:
            month = _MONTHS[s.group("month").lower().rstrip(".")]
            year = d.year - 1 if month >= d.month else d.year
            return min(said, datetime(year, month, 1, tzinfo=settings.tz()).timestamp())
        b = _BEEN_FOR.search(text)
        if not b:
            return None
        n = re.sub(r"\s+", " ", (b.group("n") or b.group("n_b")).lower())
        count = int(n) if n.isdigit() else _BACK_WORDS[n]
        unit = (b.group("unit") or b.group("unit_b"))[0].lower()
        return min(said, said - count * _UNIT_SECONDS[unit])
    rel = re.sub(r"\s+", " ", m.group("rel").lower())
    if m.group("lwd"):
        back = (d.weekday() - _WEEKDAYS.index(m.group("lwd").lower())) % 7 or 7
        return min(said, _midnight(d - timedelta(days=back)).timestamp())
    if m.group("unit"):
        n = re.sub(r"\s+", " ", m.group("n").lower())
        count = int(n) if n.isdigit() else _BACK_WORDS[n]
        unit = m.group("unit")[0].lower()
        if unit == "d":
            return min(said, _midnight(d - timedelta(days=count)).timestamp())
        if unit == "m":
            return min(said, _month_start(d.year, d.month, -count).replace(day=min(d.day, 28)).timestamp())
        return min(said, said - count * _UNIT_SECONDS[unit])
    if m.group("month"):
        month = _MONTHS[m.group("month").lower().rstrip(".")]
        if m.group("year"):
            year = int(m.group("year"))
        elif month > d.month or (month == d.month and m.group("mword").lower() == "last"):
            year = d.year - 1   # "back in December", said in March: last December
        else:
            year = d.year
        return min(said, datetime(year, month, 1, tzinfo=settings.tz()).timestamp())
    if m.group("yr"):
        return min(said, datetime(int(m.group("yr")), 1, 1, tzinfo=settings.tz()).timestamp())
    if rel == "the day before yesterday":
        start = _midnight(d - timedelta(days=2))
    elif rel in ("yesterday", "last night"):
        start = _midnight(d - timedelta(days=1))
    elif rel == "last week":
        start = _midnight(d - timedelta(days=7))
    elif rel == "last month":
        start = _month_start(d.year, d.month, -1)
    elif rel == "last year":
        start = datetime(d.year - 1, 1, 1, tzinfo=settings.tz())
    else:
        return None
    return min(said, start.timestamp())


def _period_edge(m, d):
    """The day an _EDGE match names ("end of next month" -> its last day), or None for a bare "month"/"the year"."""
    edge, which = (m.group("edge") or "").lower(), (m.group("which") or "").lower()
    if not edge and which not in ("next", "coming"):
        return None
    per, ahead = m.group("per").lower(), 1 if which in ("next", "coming") else 0
    if per == "month":
        first = _month_start(d.year, d.month, ahead)
        span = 1
    elif per == "quarter":
        first = _month_start(d.year, 3 * ((d.month - 1) // 3) + 1, 3 * ahead)
        span = 3
    else:
        first = datetime(d.year + ahead, 1, 1, tzinfo=settings.tz())
        span = 12
    if edge == "end":
        return _month_start(first.year, first.month, span) - timedelta(days=1)
    return first


def _future_date(sentence, d):
    """The first date after `d` that a future phrase in the sentence names, or None."""
    for m in _EDGE.finditer(sentence):
        when = _period_edge(m, d)
        if when is not None:
            return when if when.date() > d.date() else None
    m = _FUTURE_REL.search(sentence)
    if m and m.group("n2"):
        n = re.sub(r"\s+", " ", m.group("n2").lower())
        count = int(n) if n.isdigit() else _FWD_WORDS[n]
        unit = m.group("unit2")[0].lower()
        if unit == "m":
            return _month_start(d.year, d.month, count).replace(day=min(d.day, 28))
        return _midnight(d + timedelta(days={"d": 1, "w": 7, "y": 365}[unit] * count))
    if m:
        if m.group("dat"):
            return _midnight(d + timedelta(days=2))
        if m.group("tom"):
            return _midnight(d + timedelta(days=1))
        if m.group("wd"):
            ahead = (_WEEKDAYS.index(m.group("wd").lower()) - d.weekday()) % 7 or 7
            return _midnight(d + timedelta(days=ahead))
        if m.group("per"):
            per = m.group("per").lower()
            if per == "week":
                return _midnight(d + timedelta(days=7 - d.weekday()))  # next Monday
            if per == "month":
                return _month_start(d.year, d.month, 1)
            return datetime(d.year + 1, 1, 1, tzinfo=settings.tz())
        n = re.sub(r"\s+", " ", m.group("n").lower())
        count = int(n) if n.isdigit() else _FWD_WORDS[n]
        unit = m.group("unit")[0].lower()
        if unit == "m":
            return _month_start(d.year, d.month, count).replace(day=min(d.day, 28))
        days = {"d": 1, "w": 7, "y": 365}[unit] * count
        return _midnight(d + timedelta(days=days))
    m = _NEXT_MONTH.search(sentence)
    if m:  # "not until next September": the next one after this month (said in September: a year on)
        month = _MONTHS[m.group("month").lower().rstrip(".")]
        return datetime(d.year + (month <= d.month), month, 1, tzinfo=settings.tz())
    for rx in (_DAY_MONTH, _MONTH_DAY):
        m = rx.search(sentence)
        if m:
            month = _MONTHS[m.group("month").lower().rstrip(".")]
            try:
                day = int(m.group("day"))
                year = int(m.group("year")) if m.group("year") else d.year
                when = datetime(year, month, day, tzinfo=settings.tz())
                if not m.group("year") and when.date() <= d.date():
                    when = datetime(year + 1, month, day, tzinfo=settings.tz())
            except ValueError:
                return None
            return when if when.date() > d.date() else None
    m = _MONTH_ONLY.search(sentence)
    if m:
        month = _MONTHS[m.group("month").lower().rstrip(".")]
        if m.group("year"):
            when = datetime(int(m.group("year")), month, 1, tzinfo=settings.tz())
            return when if when.date() > d.date() else None
        if month == d.month:
            return None  # "in December", said in December: this month, not a later start
        return datetime(d.year + (month < d.month), month, 1, tzinfo=settings.tz())
    return None


def future_start(text, said):
    """When a fact the message says begins later begins ("I'm joining them on March 3"), or None."""
    d = _local(said)
    for sentence in _SENTENCES.findall(str(text or "")):
        if not _FUTURE_CUE.search(sentence) or _CANCELLED.search(sentence) or _PERFECT.search(sentence):
            continue
        when = _future_date(sentence, d)
        if when is not None and when.timestamp() > said:
            return when.timestamp()
    return None


_FUTURE_Q = re.compile(r"\b(?:will|going\s+to|gonna|joining|moving\s+to|switching\s+to|starting|next|upcoming|planning|"
                       r"plan\s+to|about\s+to|new)\b", re.I)


def asks_future(query):
    """"Which company am I joining?", "Where will I live?": the question is about a planned change, not the present."""
    return bool(_FUTURE_Q.search(str(query or "")))


_PLAN_FIRST = re.compile(r"^\W*(?:moving|joining|switching|starting|shifting|relocating|porting|transferring)\b", re.I)


def plans_a_change(content):
    """recall.as_of.future_starts: a texting-style plan with the subject left out ("Moving to Hyderabad next month") is
    about the user, as "moved to Hyderabad" already is (updates.about_the_user)."""
    return bool((settings.get("recall.as_of", {}) or {}).get("future_starts", False) and _PLAN_FIRST.match(str(content or "")))


def pending_now(query, memories, now):
    """An as-of time of `now` for a question about the present when a candidate memory's fact only begins later ("I start
    at Atlassian in three weeks", said two days ago: "Where do I work?" is still the old job), else None."""
    cfg = settings.get("recall.as_of", {}) or {}
    if not cfg.get("future_starts", False) or asks_future(query):
        return None
    from backend.brain.memory.updates import asks_about_now
    if not asks_about_now(query):
        return None
    if any(effective_time(m) > now for m in memories):
        return {"at": now, "phrase": "", "pending": True}
    return None


def dated_change(memory):
    """recall.as_of.dated_changes: the message itself dates a change of the user's situation -- a start date ahead
    ("start date is next week", "moving to Hyderabad next month") or back ("joined Zomato last week", "since March
    I've been in Lisbon"). Durations ("worked at Infosys for three years") are not changes."""
    said = float(memory.get("timestamp") or 0.0)
    text = str(memory.get("content") or "")
    if not said:
        return False
    cfg = settings.get("recall.as_of", {}) or {}
    if cfg.get("future_starts", False) and future_start(text, said) is not None:
        return True
    if cfg.get("relative_starts", False) and relative_start(text, said) is not None:
        return True
    return effective_time(memory) < said and _SINCE.search(text) is not None


_SAME = re.compile(r"\bsame\s+(?:role|company|job|team|title|position|employer|office|place|manager|boss|school|gym|"
                   r"address|flat|house|everything)\b|\bnothing\s+(?:else\s+)?changes\b", re.I)
_RELATION = re.compile(r"\bmy\s+(?:\w+\s+)?(?P<rel>wife|husband|partner|friend|bestie|sister|brother|sis|bro|mom|mum|mother|"
                       r"dad|father|son|daughter|kid|colleague|coworker|co-worker|teammate|flatmate|roommate|cousin|aunt|"
                       r"uncle|girlfriend|boyfriend|gf|bf|fianc[eé]e?|neighbou?r|niece|nephew|in-laws?|parents?)\b", re.I)


def change_for_user(memory, query):
    """recall.as_of.dated_changes guards (set 9 / dev development, 10 Dec 2026): a dated message counts as the user's
    change only when it is not about a relative or friend the question does not ask about ("my wife Mireille starts
    at Holloway next month" does not answer "Where was I working?") and does not say nothing changed ("my contract
    renews from april, same role")."""
    text = str(memory.get("content") or "")
    if _SAME.search(text):
        return False
    q = str(query or "").lower()
    return not any(m.group("rel").lower() not in q for m in _RELATION.finditer(text))


def names_earlier_value(memory, others):
    """The reader's span is the value an earlier message already named: "Left Stripe for Plaid, start date is next
    week" read as "Left Stripe". A dated change answers with the new value only (recall.as_of.dated_changes)."""
    start = effective_time(memory)
    words = {w for w in re.findall(r"[a-z0-9]+", str(memory.get("answer") or "").lower()) if len(w) >= 4}
    return bool(words) and any(effective_time(o) < start and words & set(re.findall(r"[a-z0-9]+", str(o.get("content") or "").lower()))
                               for o in others if o is not memory)


# recall.as_of.corrections: a later message saying an earlier one was a mistake ("oops earlier i said Kestrel,
# autocorrect, it's Kessel Insurance, always has been"). Developed on set 10's correction group (10 Dec 2026).
_CORRECTION = re.compile(
    r"\b(?:mis-?\s?spoke|typo|auto-?correct(?:ed)?|ignore\s+what\s+i\s+said|i\s+was\s+wrong|got\s+(?:it|that)\s+wrong|"
    r"my\s+bad|my\s+mistake|brain\s+fart|scratch\s+that|wait\s+no|(?:sorry|oops)\W+i\s+meant|i\s+meant(?!\s+to\b)|"
    r"meant\s+to\s+say|mix(?:ed|ing)\s+(?:(?:it|them|the|their|those|both)\s+)?(?:names\s+)?up|"
    r"mix(?:ed|ing)\s+up\s+(?:the\s+|their\s+)?names|"
    r"earlier\s+i\s+(?:said|told\s+you|wrote|mentioned)|i\s+(?:said|told\s+you|wrote)\s+\S+\s+(?:earlier|before)|"
    r"(?:it\s+was|it'?s|was)\s+\S+(?:\s+\S+)?\s+all\s+along|"
    r"(?:it'?s\s+been|it\s+has\s+been|it\s+was|has\s+been)\s+\S+(?:\s+\S+)?\s+the\s+whole\s+time)\b|"
    r"^\W*correction\b|\bcorrection\s*[:,-]|,\s*always\s+(?:has\s+been|was)\b", re.I)
# "not GTBank, Zenith." -- a message that opens by negating a name and gives another (set 11 development)
_NOT_X_Y = re.compile(r"^\W*(?:no\W+)?not\s+[A-Z][\w.&'-]*(?:\s+[A-Z][\w.&'-]*)?\s*[,;:-]\s*(?:it'?s\s+|its\s+)?[A-Za-z]")


def says_correction(text):
    text = str(text or "")
    return bool(_CORRECTION.search(text) or _NOT_X_Y.search(text))


_WHEN = (r"(?:yesterday|today|tonight|this\s+morning|(?:last|this)\s+(?:week|month|weekend|monday|tuesday|wednesday|"
         r"thursday|friday|saturday|sunday)|monday|tuesday|wednesday|thursday|friday|saturday|sunday|\d+\s+(?:days?|weeks?)\s+ago)")
# a change the message itself dates: "my manager is Yuki Mori since monday", "moved to Medellín last week"
_CHANGE_SAID = re.compile(r"\bsince\s+" + _WHEN + r"\b|\b(?:moved|joined|started|switched|transferred|relocated|"
                          r"changed|became)\b[^.!?\n]{0,40}\b" + _WHEN + r"\b", re.I)


def is_correction(memory):
    """A message that says an earlier one was a mistake, and does not itself date a change: "turns out i was wrong
    about bogotá being forever, moved to Medellín last week" and "correction to my org chart notes: ... my manager is
    Yuki Mori since monday" are changes (set 11, 10 Dec 2026)."""
    text = str(memory.get("content") or "")
    return says_correction(text) and not _CHANGE_SAID.search(text) and not dated_change(memory)


def _words(text, n=3):
    return {w for w in re.findall(r"[a-z0-9]+", str(text or "").lower()) if len(w) >= n}


def corrections(memories):
    """{id(corrected memory): correction memory}: a correction fixes the latest earlier memory whose answer (the
    mistaken value the reader read from it) the correction names ("earlier i said Kestrel" fixes "i work at Kestrel
    Insurance")."""
    if not (settings.get("recall.as_of", {}) or {}).get("corrections", False):
        return {}
    fixed, said_fix = {}, {id(m) for m in memories if is_correction(m)}
    for c in memories:
        if id(c) not in said_fix:
            continue
        said, words = float(c.get("timestamp") or 0.0), _words(c.get("content"))
        earlier = [o for o in memories if o is not c and float(o.get("timestamp") or 0.0) < said and o.get("answer")
                   and _words(o.get("answer"), 4) & words and id(o) not in said_fix]
        if earlier:
            fixed[id(max(earlier, key=lambda o: float(o.get("timestamp") or 0.0)))] = c
    return fixed


def repeats_mistake(correction, corrected):
    """The reader's span of a correction is the mistaken value ("we live in Monterrey, not guadalajara" read as
    "guadalajara"): every word of it is already in the corrected message."""
    span = _words(correction.get("answer"))
    return not span or span <= _words(corrected.get("content"))


_SPLIT_MISTAKE = re.compile(r"\s*(?:\bbut\b|\bnot\b|\bactually\b|\bit'?s\b|\bit\s+is\b|[,;])\s*", re.I)


def drop_mistake(answer, corrected):
    """A correction's span that also holds the mistaken value ("Bocconi but it's Politecnico"): the last part that is
    not already in the corrected message ("Politecnico"). Unchanged when the span has no such part to split off."""
    old = _words(corrected.get("content"))
    parts = [x.strip(" .!?") for x in _SPLIT_MISTAKE.split(str(answer or ""))]
    new = [x for x in parts if _words(x) and not _words(x) <= old]
    return new[-1] if len(parts) > 1 and new else answer


def cancelled_before_start(memory, others):
    """A plan voided before it began: "transfer to amsterdam approved! takes effect 1 september", then "amsterdam
    transfer got cancelled, staying in dublin" said in between."""
    said, start = float(memory.get("timestamp") or 0.0), effective_time(memory)
    if start <= said:
        return False
    words = {w for w in re.findall(r"[a-z0-9]+", str(memory.get("answer") or "").lower()) if len(w) >= 3}
    return any(said < float(o.get("timestamp") or 0.0) <= start and _CANCELLED.search(str(o.get("content") or ""))
               and (not words or words & set(re.findall(r"[a-z0-9]+", str(o.get("content") or "").lower())))
               for o in others if o is not memory)


def effective_time(memory):
    said = float(memory.get("timestamp") or 0.0)
    text = str(memory.get("content") or "")
    if not said:
        return said
    cfg = settings.get("recall.as_of", {}) or {}
    if cfg.get("future_starts", False):
        start = future_start(text, said)
        if start is not None:
            return start
    if cfg.get("durations", True):
        start = _duration_start(text, said)
        if start is not None:
            return min(said, start)
    if cfg.get("relative_starts", False):
        start = relative_start(text, said)
        if start is not None:
            return start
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
