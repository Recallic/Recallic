"""
Decision memory: "why did we pick X?".

A decision is an ordinary memory whose client metadata carries `kind: "decision"` and the fields
{subject, choice, reasons, alternatives, sources}. Its text is written from the fields, so ordinary recall finds it;
its row is keyed by the normalised subject (entity_id) and relation "decision", so every decision on a subject is one
indexed lookup.

Nothing is overwritten. Within one partition (a user, or a Recallic Spaces space), the latest decision on a subject,
by the time it was made, is the current one; the earlier ones are its history and stay recallable ("what did we use
before?"). Who decided is the memory's writer (agent_id), which the API takes from the key, never from the request.
No LLM: the caller that makes a decision already knows its fields.
"""
import re
import unicodedata

RELATION = "decision"
KIND = "decision"

MAX_SUBJECT = 200
MAX_CHOICE = 500
MAX_ITEMS = 20
MAX_ITEM = 500

_ARTICLES = {"the", "a", "an", "our", "we", "my", "your", "their"}


def subject_key(subject):
    """
    The comparable form of a subject: case, accents, punctuation and a leading article dropped, spaces collapsed.
    "The Orders DB" and "orders-db" give "orders db". Empty when nothing is left.
    """
    s = unicodedata.normalize("NFKD", str(subject or "")).encode("ascii", "ignore").decode("ascii").lower()
    words = re.findall(r"[a-z0-9]+", s)
    while words and words[0] in _ARTICLES:
        words = words[1:]
    return " ".join(words)[:MAX_SUBJECT]


def _clean_list(values, limit=MAX_ITEMS, size=MAX_ITEM):
    out = []
    for v in values or []:
        if not isinstance(v, str):
            continue
        v = " ".join(v.split())[:size]
        if v and v not in out:
            out.append(v)
    return out[:limit]


def normalise(fields):
    """
    The decision fields as stored, or None if they do not make a decision (no subject or no choice).
    Unknown keys are dropped; lists are trimmed and de-duplicated; the subject key is always recomputed here.
    """
    if not isinstance(fields, dict):
        return None
    subject = " ".join(str(fields.get("subject") or "").split())[:MAX_SUBJECT]
    choice = " ".join(str(fields.get("choice") or "").split())[:MAX_CHOICE]
    key = subject_key(subject)
    if not key or not choice:
        return None
    return {"subject": subject, "subject_key": key, "choice": choice,
            "reasons": _clean_list(fields.get("reasons")),
            "alternatives": _clean_list(fields.get("alternatives"), size=MAX_SUBJECT),
            "sources": _clean_list(fields.get("sources"))}


def render(d):
    """The memory text for a decision: one plain paragraph that ordinary search can match."""
    text = f"Decision on {d['subject']}: {d['choice']}."
    if d.get("reasons"):
        text += " Why: " + "; ".join(r.rstrip(".") for r in d["reasons"]) + "."
    if d.get("alternatives"):
        text += " Considered instead: " + ", ".join(d["alternatives"]) + "."
    if d.get("sources"):
        text += " Sources: " + ", ".join(d["sources"]) + "."
    return text


def of(memory):
    """The decision fields of a stored memory (a row with parsed or JSON metadata), else None."""
    meta = memory.get("metadata") if isinstance(memory, dict) else None
    if isinstance(meta, str):
        import json
        try:
            meta = json.loads(meta)
        except ValueError:
            return None
    client = (meta or {}).get("client") if isinstance(meta, dict) else None
    if not isinstance(client, dict) or client.get("kind") != KIND:
        return None
    return normalise(client.get("decision"))


def client_metadata(fields, extra=None):
    """Client metadata for storing a decision: the caller's own metadata plus kind, fields and first source."""
    d = normalise(fields)
    if d is None:
        raise ValueError("a decision needs a subject and a choice")
    out = dict(extra or {})
    out["kind"] = KIND
    out["decision"] = {k: v for k, v in d.items() if k != "subject_key"}
    if d["sources"] and not out.get("source"):
        out["source"] = d["sources"][0]
    return d, out


# ----------------------------------------------------------------------------------------------------------------
# Recall: answering decision questions from the recorded decisions (MemoryManager.retrieve)
# ----------------------------------------------------------------------------------------------------------------
_WHO = r"(?:we|you|they|i|the team|our team|the company|everyone)"
_CHOOSE = (r"(?:pick(?:ed)?|choose|chose|chosen|go(?:ne)? with|went with|decide(?:d)?(?: on| to use| to go with)?|"
           r"settle(?:d)? on|select(?:ed)?|opt(?:ed)? for|switch(?:ed)? to|move(?:d)? to|land(?:ed)? on|use|using|"
           r"adopt(?:ed)?|standardi[sz]e(?:d)? on)")
_KINDS = [
    # "Are we still on MySQL?", "Do we still use Redis?", "Is PostgreSQL still the choice for orders?"
    ("still", re.compile(rf"\b(?:are|is|do|does|have|has)\s+{_WHO}?\s*still\b|\bstill\s+(?:true|the (?:plan|choice|decision)|"
                         rf"using|on|with|go(?:ing)? with)\b", re.I)),
    # "What did we use before PostgreSQL?", "What was the orders database before?", "previously"
    ("before", re.compile(rf"\b(?:before|previously|used to|prior to|earlier choice|originally|at first)\b", re.I)),
    # "Why PostgreSQL over DynamoDB?", "why did we pick X instead of Y"
    ("over", re.compile(r"\bwhy\b.*\b(?:over|instead of|rather than|and not|vs\.?|versus)\s+(?P<other>[\w .#+-]{2,60}?)\s*\??$",
                        re.I)),
    ("why", re.compile(rf"\bwhy\b.*\b{_CHOOSE}\b|\bwhy\b.*\b(?:decision|choice)\b|\breasons?\s+(?:for|behind|why)\b|"
                       rf"\breasoning\s+(?:for|behind)\b|\bwhat (?:made|led) {_WHO}\b.*\b{_CHOOSE}\b", re.I)),
    ("what", re.compile(rf"\bwhat\s+(?:did|have|has|do|does)\s+{_WHO}\s+(?:{_CHOOSE}|decide(?:d)?|agree(?:d)?(?: on)?)\b|"
                        rf"\bwhat(?:'s|’s| is| was| are| were)\s+(?:the|our|their)\s+(?:decision|choice|pick|call)\b|"
                        rf"\bwhich\b.*\b(?:did|have|do)\s+{_WHO}\s+{_CHOOSE}\b|"
                        rf"\bwhat\s+(?:do|does|are|is)\s+{_WHO}\s+us(?:e|ing)\s+for\b|\bwhat (?:was|got) decided\b", re.I)),
]
_STOP = {"the", "a", "an", "our", "we", "for", "of", "to", "on", "in", "and", "or", "with", "is", "are", "did", "do",
         "why", "what", "which", "still", "use", "using", "used", "pick", "picked", "choose", "chose", "decide",
         "decided", "decision", "choice", "before", "over", "instead", "it", "that", "this", "team", "you", "they",
         "was", "were", "be", "go", "went", "have", "has"}


# Calendar words: a choice made only of these and numbers ("July 15", "7 days") is named only with its numbers too
_CAL = {"day", "days", "week", "weeks", "month", "months", "year", "years", "hour", "hours", "minute", "minutes",
        "today", "tomorrow", "weekend", "weekly", "daily", "monthly", "quarter",
        "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
        "january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november",
        "december", "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept", "oct", "nov", "dec"}
_WHO_Q = re.compile(r"\W*(?:who|whom|whose)\b", re.I)  # decision answers never say who decided: ordinary recall
# "Are we still NOT doing a public launch?": a Yes/No would answer the opposite question (dogfood, 6 Dec)
_NEGATED = re.compile(r"\b(?:not|no|never|nobody|none)\b|n['’]t\b", re.I)


def negated(query):
    return bool(_NEGATED.search(str(query or "")))


def question_kind(query):
    """"why" | "over" | "what" | "still" | "before" when the question asks about a decision, else None."""
    q = " ".join(str(query or "").split())
    if _WHO_Q.match(q):
        return None
    if re.match(r"\W*why\b", q, re.I):  # "Why did we choose Auth0 originally?" asks why, not what came before
        for kind, rx in _KINDS[2:4]:
            if rx.search(q):
                return kind
    for kind, rx in _KINDS:
        if rx.search(q):
            return kind
    return None


# ---- the looser second tier (used only when the strict match above finds nothing; dev set
# eval/data/dev/decisions/e2e_dev.jsonl). It accepts more ways of asking and of naming a choice or a subject, and
# guards against wrong answers by asking that exactly one subject wins and that the question has no other
# unexplained content words. ----
_LOOSE_WHAT = re.compile(
    r"^\W*(?:so\s+)?(?:what|which)(?:'s|’s| is| are| was)?\s+(?:our|the)\b|"
    r"\bwhat\s+(?:do|does|are|is)\s+(?:we|you|they)\s+(?:use|using|run|running|on)\b|"
    r"\b(?:what|which)\b.*\b(?:did|have|has)\s+(?:we|you|they|the team)\s+(?:decide|pick|choose|go with|settle|land)|"
    r"\bwhere\s+(?:is|are|do|does)\b.*\b(?:host(?:ed)?|run(?:ning)?|deployed)\b|"
    r"^\W*(?:what|which)\b.*\b(?:now|these days|right now|today|currently|nowadays)\W*$|"
    r"\b(?:what|which)\s+\w+(?:\s+\w+)?\s+(?:do|does|did|are|is)\s+(?:we|you|they|[\w-]+(?:\s+folks)?)\s+(?:use|using|run|running|pick|on)\b|"
    r"\bwhen\s+(?:are|is|do|does|will)\s+(?:we|the|our)\b.*\b(?:launch(?:ing)?|releas(?:e|ing)|ship(?:ping)?|go(?:ing)? live)\b",
    re.I)
_SYN = {"db": "database", "dbs": "database"}
_LOOSE_OK_WORDS = ("move moved moving switch switched go went back drop dropped stop leave ditch replace replaced pick "
                   "picked choose chose chosen select selected adopt adopted use run ship host hosted now current "
                   "currently again originally first initially yet these days right at any more anymore still "
                   "really exactly actually end up ended about regarding where when how who often same plan true case "
                   # category words a question uses for the subject or choice ("what search engine powers ...")
                   "power powers built build tool framework engine serve serves handle handles vendor provider "
                   "platform library stack format policy kit folks give")
# "Why did Duolingo choose GPT-4?": someone else's decision, never answered from ours
_TEAMS = (r"we|you|they|i|us|the team|our team|everyone|data|infra|mobile|web|backend|frontend|qa|ops|billing|design|"
          r"product|platform|security|sre|devops|eng|engineering|android|ios|finance|legal|hr|support|sales|marketing|"
          r"leadership|management|the \w+ team|\w+ team")
_THIRD = re.compile(rf"\b(?:did|does|has|have)\s+(?!(?:{_TEAMS})\b)[\w&.'-]+(?:\s+[\w&.'-]+)?"
                    r"\s+(?:choose|chose|pick|picked|select|selected|go with|decide|decided|adopt|adopted|use)\b", re.I)
_LOOSE_STILL = re.compile(r"\b(?:is|are|do|does|can)\b.*\bstill\b|^\W*still\b", re.I)
# A question about the asker ("What mobile network am I on now?", "where do I live?"): personal memory, not a team
# decision, unless it names a decision's subject (gemini_e2e3 traps: "Mobile" in the choice "Route Mobile").
_ME = re.compile(r"\b(?:i|i'?m|i'?ve|i'?d|me|my|mine|myself)\b", re.I)
_DROP = re.compile(r"\b(?:drop(?:ped)?|ditch(?:ed)?|stop(?:ped)? using|leave|left|abandon(?:ed)?|retire(?:d)?|kill(?:ed)?|"
                   r"move(?:d)? (?:off|away from)|switch(?:ed)? (?:off|away from|from)|get rid of|got rid of)\b", re.I)


def _stem(w):
    if len(w) > 5 and w.endswith("ing"):
        w = w[:-3]
        return w[:-1] if len(w) > 2 and w[-1] == w[-2] else w
    if len(w) > 4 and w.endswith("ed"):
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def _ltokens(text, min_part=1):
    """Words for the loose tier: stemmed, hyphenated words also as their parts (of min_part letters or more) and
    joined ("on-call", "oncall")."""
    out = set()
    for w in re.findall(r"[a-z0-9][a-z0-9.+#-]*", str(text or "").lower()):
        w = w.strip(".-")
        forms = [w] + ([x for x in w.split("-") if len(x) >= min_part] + [w.replace("-", "")] if "-" in w else [])
        for f in forms:
            f = _SYN.get(f, f)
            if f and f not in _STOP:
                out.add(_stem(f))
    return out


_LOOSE_OK = _ltokens(_LOOSE_OK_WORDS)


def _initials(choice):
    """"React Native" -> "rn", "GitHub Actions" -> "gha", "Material UI" -> "mui"; None for one word."""
    parts = re.findall(r"[A-Z]{2,}(?![a-z])|[A-Z]?[a-z]+|\d+", str(choice or ""))
    if len(parts) < 2:
        return None
    return "".join(p.lower() if p.isupper() else p[0].lower() for p in parts)


def _name_like(tok, choice):
    """Whether `tok` comes from a word of the choice that looks like a name: capitalised or with a digit
    ("Kafka", "SQS", "k6", "Tuesday"), not a plain lowercase word ("live", "async")."""
    for w in re.findall(r"[A-Za-z0-9][A-Za-z0-9.+#-]*", str(choice or "")):
        if tok in _ltokens(w) and (any(c.isupper() for c in w) or any(c.isdigit() for c in w)):
            return True
    return False


def loose_kind(query):
    """The question kind for the loose tier: the strict kinds plus plainer "what" questions."""
    q = " ".join(str(query or "").split())
    if _WHO_Q.match(q):
        return None
    return question_kind(q) or ("why" if re.search(r"\bwhy\b", q, re.I) else None) or \
        ("still" if _LOOSE_STILL.search(q) else None) or ("what" if _LOOSE_WHAT.search(q) else None)


def match_loose(query, groups):
    """
    [(group, named_decision)] for the one decision group the question is about, or [] (see the tier note above).
    A choice counts as named by any of its distinctive words (used by no other group), its initials or a long prefix;
    a subject by half or more of its words.
    """
    q = _ltokens(query)
    raw = set(re.findall(r"[a-z0-9][a-z0-9.+#-]*", str(query or "").lower()))
    if not q or _THIRD.search(str(query)):
        return []
    personal = bool(_ME.search(str(query or "")))
    owner = {}
    for i, g in enumerate(groups):
        for d in g["history"]:
            for t in _ltokens(d["choice"]) | _ltokens(g["subject"]):
                owner.setdefault(t, set()).add(i)

    def hits(choice, i, qt=q):
        # a word a replaced choice shares with its own subject ("OCR" in "Tesseract OCR" for "scanned lab report OCR")
        # names the subject, not that old choice (gemini_e2e3 s13: it picked the first of three OCR choices); for
        # the current choice it may still count ("viewer" in "OHIF Viewer v3"): the answer is the current one anyway
        subj_t = set() if choice == groups[i]["current"]["choice"] else _ltokens(groups[i]["subject"])
        toks = {t for t in _ltokens(choice, min_part=4) if (len(t) >= 3 or any(c.isdigit() for c in t))
                and owner.get(t) == {i} and t not in subj_t}
        found = toks & qt
        if len(found) == 1 and not _name_like(next(iter(found)), choice):
            found = set()  # one plain word ("live" in "75-minute live pairing") does not name a choice
        found |= {t for t in toks if len(t) >= 6 for w in qt if len(w) >= 5 and t.startswith(w) and t != w}
        ini = _initials(choice)
        if ini and len(ini) >= 2 and ini in raw:
            found.add(ini)
        own = _ltokens(choice)
        if found and all(t in _CAL or t.isdigit() for t in own):  # a choice made only of dates ("August 1")
            digits = {t for t in own if t.isdigit()}
            if not digits or not digits <= raw:
                return set()  # "August" alone does not name "August 1"
        return found

    parts = over_parts(query)
    q_main = _ltokens(parts[0]) if parts else q
    scored = []
    for i, g in enumerate(groups):
        subj = _ltokens(g["subject"])
        cover = subj & q
        per = [(len(hits(d["choice"], i, q_main)), n, d) for n, d in enumerate(g["history"])]
        best_n, _, best = max(per, key=lambda x: (x[0], x[1]))
        if not best_n and parts:  # "why X over Y" with X unnamed: Y was replaced by the decision asked about
            rep_ = replacement_of(g, lambda d, i=i: hits(d["choice"], i, _ltokens(parts[1])))
            if rep_ is not None:
                best_n, best = 1, rep_
        subject_hit = bool(subj) and len(cover) * 2 >= len(subj) and any(len(t) >= 3 for t in cover)
        if not best_n and not subject_hit:
            continue
        if personal and not subject_hit:
            continue
        known = subj | _LOOSE_OK | {t for d in g["history"] for x in [d["choice"], *d["alternatives"]] for t in _ltokens(x)}
        left = {t for t in q - known if len(t) > 2 and not any(
            (k.startswith(t) or t.startswith(k)) for k in known if min(len(t), len(k)) >= 5)}
        if len(left) > min(2, best_n):
            continue
        scored.append((best_n + len(cover) / max(1, len(subj)), g, best if best_n else None))
    if not scored:
        return []
    scored.sort(key=lambda x: -x[0])
    if len(scored) > 1 and scored[1][0] == scored[0][0]:
        return []  # two subjects fit equally: no decision answer
    _, g, named = scored[0]
    if named is not None and named["replaced_by"] is not None and _DROP.search(str(query)) and \
            loose_kind(query) == "why":
        named = next(d for d in g["history"] if d["memory_id"] == named["replaced_by"])  # why it was replaced
    return [(g, named)]


def _tokens(text):
    out = set()
    for w in re.findall(r"[a-z0-9][a-z0-9.+#-]*", str(text or "").lower()):
        w = w.strip(".-")
        if w and w not in _STOP:
            out.add(w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w)
    return out


def _named(name, words):
    """Whether every distinctive word of `name` (a subject, a choice) is in the question's words."""
    t = {w for w in _tokens(name) if not w.isdigit()} or _tokens(name)
    if t and all(w in _CAL or _stem(w) in _CAL for w in t):
        t = _tokens(name)  # "July 15": "july" alone does not name it
    return bool(t) and t <= words and any(len(w) >= 3 for w in t)


def over_parts(query):
    """("why X", "Y") for "why X over / instead of / rather than Y", else None."""
    q = " ".join(str(query or "").split())
    m = _KINDS[2][1].search(q) if re.search(r"\bwhy\b", q, re.I) else None
    return (q[:m.start("other")], m.group("other")) if m else None


def replacement_of(group, names_y):
    """The decision that replaced the earlier choice Y the question names ("why SQS FIFO over Redis Streams?" when
    Redis Streams was replaced by Amazon SQS FIFO), else None."""
    y = next((d for d in group["history"] if d["replaced_by"] is not None and names_y(d)), None)
    return next((d for d in group["history"] if y and d["memory_id"] == y["replaced_by"]), None)


def match(query, groups):
    """
    The decision groups (MemoryManager.decisions) this question is about, best first, each as
    (group, named_decision): named_decision is the decision whose choice the question names (any in the history),
    or None when only the subject is named. Empty when the question names neither a subject nor a choice.
    """
    words = _tokens(query)
    parts = over_parts(query)
    name_words = _tokens(parts[0]) if parts else words  # "why X over Y": only X can be the decision asked about
    scored = []
    for g in groups:
        subject_hit = _named(g["subject"], words)
        named = next((d for d in reversed(g["history"]) if _named(d["choice"], name_words)), None)
        if named is None and parts:
            named = replacement_of(g, lambda d: _named(d["choice"], _tokens(parts[1])))
        alt_hit = any(_named(a, words) for d in g["history"] for a in d["alternatives"])
        score = 2 * subject_hit + 2 * (named is not None) + alt_hit
        if subject_hit or named is not None:
            scored.append((score, g["current"]["decided_at"], g, named))
    scored.sort(key=lambda x: (-x[0], -x[1]))
    if not scored:
        return []
    top = scored[0][0]
    return [(g, named) for s, _, g, named in scored if s == top]


def still_named(query, group):
    """
    For a "still" question matched on its subject alone: (True, the decision whose choice the question's words fit
    best, calendar words included; the current one when the question names no choice at all), or (False, None) when
    the question names something that is none of the recorded choices ("is the courses db still on Mongo?"): a
    Yes/No from the current decision would then be a guess.
    """
    q = _ltokens(query)
    best, best_n = None, 0
    for d in group["history"]:
        n = len(_ltokens(d["choice"], min_part=4) & q)
        if n and n >= best_n:
            best, best_n = d, n
    if best is not None:
        return True, best
    known = _ltokens(group["subject"]) | _LOOSE_OK | {t for d in group["history"] for t in _ltokens(d["choice"])}
    left = {t for t in q - known if len(t) > 2}
    return (False, None) if left else (True, group["current"])


def _day(ts, tz):
    from datetime import datetime
    return datetime.fromtimestamp(float(ts), tz).strftime("%-d %b %Y")


def _why(d):
    return "; ".join(r.rstrip(".") for r in d["reasons"]) if d["reasons"] else None


def answer(kind, query, group, named, tz):
    """The answer text for one decision group: (text, the decision it is about); it starts with a capital even when
    the choice does not ("Off by default was chosen ...")."""
    text, d = _answer(kind, query, group, named, tz)
    return text[:1].upper() + text[1:], d


def _answer(kind, query, group, named, tz):
    cur, hist, subj = group["current"], group["history"], group["subject"]
    d = named or cur
    when = _day(d["decided_at"], tz)
    replaced = None if d is cur else next(x for x in hist if x["memory_id"] == d["replaced_by"])
    later = "" if replaced is None else (
        f" It was replaced on {_day(replaced['decided_at'], tz)} by {replaced['choice']}."
        + ("" if replaced is cur else f" The current decision is {cur['choice']}."))
    if kind == "still":
        if d is cur:
            return f"Yes. The decision on {subj} is still {cur['choice']} (decided {when}).", cur
        return (f"No. {subj[:1].upper() + subj[1:]} changed from {d['choice']} to {replaced['choice']} on "
                f"{_day(replaced['decided_at'], tz)}; the current decision is {cur['choice']}."), cur
    if kind == "before":
        anchor = d if named is not None else cur
        earlier = [x for x in hist if x["decided_at"] < anchor["decided_at"] or
                   (x["decided_at"] == anchor["decided_at"] and x["memory_id"] < anchor["memory_id"])]
        if not earlier:
            return f"{anchor['choice']} is the first recorded decision on {subj} ({_day(anchor['decided_at'], tz)}).", anchor
        prev = earlier[-1]
        text = f"Before {anchor['choice']}, the decision on {subj} was {prev['choice']} (decided {_day(prev['decided_at'], tz)})."
        if len(earlier) > 1:
            text += " Earlier: " + ", ".join(f"{x['choice']} ({_day(x['decided_at'], tz)})" for x in earlier[:-1]) + "."
        return text, prev
    if kind in ("why", "over"):
        why = _why(d)
        text = (f"{d['choice']} was chosen for {subj} on {when} because: {why}." if why else
                f"{d['choice']} was chosen for {subj} on {when}; no reason was recorded.")
        if kind == "over":
            m = _KINDS[2][1].search(" ".join(str(query).split()))
            other = (m.group("other") if m else "").strip(" ?.")
            if other:
                considered = any(_named(a, _tokens(other)) or _named(other, _tokens(a)) for a in d["alternatives"])
                prior = next((x for x in hist if x["replaced_by"] == d["memory_id"] and
                              (_named(x["choice"], _tokens(other)) or _named(other, _tokens(x["choice"])) or
                               _ltokens(x["choice"], min_part=4) & _ltokens(other, min_part=4))), None)
                text += (f" It replaced {prior['choice']} (decided {_day(prior['decided_at'], tz)})." if prior else
                         f" {other} was among the alternatives considered." if considered else
                         f" {other} is not recorded as one of the alternatives.")
        return text + later, d
    # "what"
    text = f"The decision on {subj} is {cur['choice']} (decided {_day(cur['decided_at'], tz)})."
    if named is not None and named is not cur:
        text = (f"{subj[:1].upper() + subj[1:]} was {named['choice']} from {when} until "
                f"{_day(replaced['decided_at'], tz)}; it is now {cur['choice']} (decided {_day(cur['decided_at'], tz)}).")
    return text, cur


# ----------------------------------------------------------------------------------------------------------------
# Picking decisions up from plain messages (setting recall.decisions.from_text, off by default)
# ----------------------------------------------------------------------------------------------------------------
# Precision first: a message counts only when it clearly records a settled decision by the team ("we decided",
# "Decision:", "<subject> is <choice>. Agreed.") and names both a subject and a choice. Anything hedged, asked,
# conditional, negated, reversed or decided by someone else is skipped. Built on eval/data/dev/decisions.
_NOT = re.compile(
    r"\?|\b(?:maybe|might|could|would|should|shall we|i'?d|i would|thinking (?:about|of)|considering|evaluating|"
    r"propos(?:e|al|ing)|suggest(?:ion)?|leaning|not sure|unsure|if|unless|someday|i vote|what if|can we|"
    r"revisit|reopen|haven'?t decided|not (?:yet )?decided|undecided|will decide|'?ll decide|to decide|"
    r"can'?t decide|decide on|decided not|decided against|not going (?:with|to)|dropped it|abandon(?:ed)?|"
    r"revert(?:ed)?|rolled back|waiting (?:on|for)|tbd|for now|options?\b|vs\.?|versus|or not)\b", re.I)
_OTHERS = re.compile(r"\b(?:they|he|she|i|the (?:board|client|customer|vendor|company|management|founders?)|"
                     r"[A-Z][a-z]+ (?:team|inc|ltd))\s+(?:have |has |had )?(?:decided|chose|picked|went with|agreed)\b")
_WE = r"(?:we|we'?ve|we'?re|we have|we are|team|the team|our team)"
_VERB = (r"(?:decided (?:to use|to go with|to stay on|to keep|on|to)|agreed (?:to use|to go with|to stay on|on|to)|"
         r"(?:have )?(?:chosen|chose|picked|selected)|settled on|went with|(?:are |'re |are now |'re now )?going with|"
         r"(?:are |'re )?(?:switching|moving|migrating) (?:from (?P<from>[\w .#+/-]{1,40}?) )?to|"
         r"(?:switched|moved|migrated) (?:from (?P<from2>[\w .#+/-]{1,40}?) )?to|standardi[sz]ed on|landed on)")
_FOR = r"(?P<subject>[\w .#+/&-]{2,60}?)"
_CHO = r"(?P<choice>[\w .#+/&-]{1,60}?)"
_END = r"(?=\s*(?:,|;|\.(?:\s|$)|$|\s+(?:because|since|as|over|instead of|rather than|not|with|starting|from now)\b))"
_P = [
    # "we decided to use PostgreSQL for the orders service", "team went with SQS for the notifications queue"
    ("verb_for", re.compile(rf"(?:^|[\s:,-]){_WE}\s+{_VERB}\s+{_CHO}\s+(?:for|as) (?:the |our )?{_FOR}{_END}", re.I)),
    # "For mobile we decided on Flutter over React Native"
    ("for_verb", re.compile(rf"\bfor (?:the |our )?{_FOR},?\s+{_WE}\s+{_VERB}\s+{_CHO}{_END}", re.I)),
    # "Logging stack decided: Loki + Grafana", "font decision: Inter", "Decision for CI: GitHub Actions"
    ("label", re.compile(rf"(?:^|[.!]\s+)(?:(?P<subject>[\w .#+/&-]{{2,40}}?)\s+(?:decision|decided|is decided|finali[sz]ed|"
                         rf"final)|decision for (?:the )?(?P<subject2>[\w .#+/&-]{{2,40}}?))\s*:\s*{_CHO}{_END}", re.I)),
    # "cache is Redis. agreed in the arch review.", "SMS provider is Twilio. Decided."
    ("is_agreed", re.compile(rf"(?:^|[,.:;]\s+|\bso\s+)(?:the |our )?(?P<subject>[\w .#+/&-]{{2,40}}?)\s+(?:is|are|set to|lives? in|"
                             rf"moves? to)\s+{_CHO}\s*(?:[.,;]|\s-)\s*(?:it'?s\s+)?(?:agreed|decided|final(?:ised|ized)?)\b", re.I)),
    # "we agreed refunds are processed within 3 business days", "we agreed: MFA is mandatory for admins",
    # "we decided that the mobile release cadence is every two weeks"
    ("we_agreed_clause", re.compile(rf"\b{_WE}\s+(?:decided|agreed)(?: that|:)?\s+(?:the |our )?(?P<subject>[\w .#+/&-]{{2,40}}?)\s+"
                                    rf"(?:is|are|will be|starts?|is processed|are processed|live in|lives in|move to|"
                                    rf"moves to)\s+(?P<choice>[^.;,]{{2,80}}?)\s*(?:going forward|from now on)?\s*(?:[.;]|$)", re.I)),
    # "we decided to move the launch to April 8"
    ("move_to", re.compile(rf"\b{_WE}\s+(?:decided|agreed) to (?:move|change|shift|set|hold|schedule) (?:the |our )?{_FOR}\s+"
                           rf"(?:to|on|for)\s+{_CHO}{_END}", re.I)),
    # "Hiring panel: we decided every loop has two engineers"
    ("subject_we", re.compile(rf"^(?P<subject>[\w .#+/&-]{{2,40}}?)\s*:\s*{_WE}\s+(?:decided|agreed)(?: that|:)?\s+"
                              rf"(?P<choice>[^.;]{{2,100}}?)\s*(?:[.;]|$)", re.I)),
    # "switched icons to Lucide, agreed with Kavya" (only with "agreed" / "decided" in the message)
    ("switched_agreed", re.compile(rf"(?:^|{_WE}\s+)(?:switched|moved|changed|migrated) (?:the |our )?{_FOR}\s+to\s+{_CHO}"
                                   rf"(?=\s*[,;.-]\s*(?:\w+\s+){{0,3}}(?:agreed|decided)\b)", re.I)),
    # "Playwright it is for e2e tests"
    ("it_is", re.compile(rf"(?:^|[.:]\s+){_CHO}\s+it is for (?:the |our )?{_FOR}{_END}", re.I)),
]
_ALT = re.compile(r"\b(?:over|instead of|rather than|replacing|dropping|not)\s+(?P<alt>[\w .#+/-]{1,40}?)(?=\s*(?:[,;.]|$|\s+(?:because|since|for)\b))", re.I)
_OUT = re.compile(r"\b(?P<alt>[\w .#+/-]{1,30}?)\s+(?:is|stays) out\b", re.I)
# "because" always gives a reason; "as" / "since" only before a clause ("with S3 as the state backend" is not a reason)
_WHY = re.compile(r"\bbecause(?: of)?\s+(?P<why>[^.;]{3,120})|\b(?:since|as)\s+(?P<why2>(?:we|it|the|our|they|"
                  r"\w+ (?:is|was|had|has|breaks|covers))[^.;]{3,120})", re.I)
_SUBJECT_STOP = {"we", "it", "this", "that", "team", "they", "i", "ok", "okay", "yes", "final", "so", "and", "now"}


_LABEL = re.compile(r"^(?:ok(?:ay)?\s+)?(?:decision|final(?: call| decision)?|decided|change of plan|update)\s*:\s*(?P<rest>.+)$", re.I)
_CLAUSE = re.compile(r"^(?:the |our )?(?P<subject>[\w .#+/&-]{2,40}?)\s+(?:is|are|moves? to|will be|stays? on|goes? to|"
                     r"(?:is |are )?set to)\s+(?P<choice>[^,;]{1,80}?)\s*$", re.I)
_SWAP = re.compile(r"^(?:the|our) (?:approved|chosen|default|official|standard|preferred|agreed) (?P<subject>.+?)"
                   r"(?: for (?:the |our )?(?:team|company|org|everyone|all))?$", re.I)
_BAD_END = {"the", "of", "a", "an", "to", "for", "on", "in", "and", "with", "our"}


def _labelled(text):
    """"Decision: the March release moves to Thursday", "OK final: GraphQL stays out, public API is REST"."""
    m = _LABEL.match(text)
    if not m:
        return None
    rest = m.group("rest").strip()
    if re.match(rf"^{_WE}\b", rest, re.I):
        return None  # "Final call: we're going with ..." is read by the verb rules
    for part in re.split(r"[,;]|\.\s", rest):
        c = _CLAUSE.match(part.strip(" ."))
        if c and not re.search(r"\b(?:out|not|no)\b", c.group("choice"), re.I):
            return c.group("subject"), c.group("choice")
    return None


def from_text(message):
    """
    (fields, rule) when a plain message records a settled team decision with a subject and a choice, else None.
    fields as normalise() takes them: {subject, choice, reasons, alternatives}. Rules only; no model.
    """
    text = " ".join(str(message or "").split())
    if not text or len(text) > 400 or _NOT.search(text) or _OTHERS.search(text):
        return None
    labelled = _labelled(text)
    candidates = [("labelled_clause", None, {"subject": labelled[0], "choice": labelled[1]})] if labelled else []
    candidates += [(rule, m, m.groupdict()) for rule, rx in _P for m in [rx.search(text)] if m]
    for rule, m, g in candidates:
        subject = (g.get("subject") or g.get("subject2") or "").strip(" -.,")
        choice = (g.get("choice") or "").strip(" -.,")
        sw = _SWAP.match(choice)
        if sw:  # "Cursor is the approved AI editor": the subject is the role, the choice the thing named
            subject, choice = sw.group("subject"), subject
        if rule == "label" and re.match(rf"^{_WE}\b", choice, re.I):  # "Hiring panel: we decided ..." is not a value
            continue
        if not subject or not choice or subject.lower() in _SUBJECT_STOP or choice.lower() in _SUBJECT_STOP:
            continue
        if rule not in ("subject_we", "we_agreed_clause") and (re.search(r"\bto\s+\w+", choice, re.I) or len(choice.split()) > 6
                                     or re.match(r"^up\b", choice, re.I)):
            continue  # a choice is a thing or a value, not a clause ("this money to buy groceries")
        if subject.lower().split()[0] in {"we", "i", "they", "it", "reminder"} or subject.lower().split()[-1] in _BAD_END:
            continue
        alts = [a.group("alt").strip() for a in _ALT.finditer(text[m.start() if m else 0:])]
        alts += [a.group("alt").strip() for a in _OUT.finditer(text)]
        frm = g.get("from") or g.get("from2")
        if frm:
            alts.insert(0, frm.strip())
        alts = [a for a in alts if a.lower() != choice.lower() and a.lower() not in _SUBJECT_STOP]
        reasons = [(w.group("why") or w.group("why2")).strip(" .") for w in _WHY.finditer(text)]
        d = normalise({"subject": subject, "choice": choice, "alternatives": alts, "reasons": reasons})
        if d is not None:
            return {k: d[k] for k in ("subject", "choice", "reasons", "alternatives")}, rule
    return None
