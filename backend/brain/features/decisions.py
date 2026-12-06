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


def question_kind(query):
    """"why" | "over" | "what" | "still" | "before" when the question asks about a decision, else None."""
    q = " ".join(str(query or "").split())
    for kind, rx in _KINDS:
        if rx.search(q):
            return kind
    return None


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
    return bool(t) and t <= words and any(len(w) >= 3 for w in t)


def match(query, groups):
    """
    The decision groups (MemoryManager.decisions) this question is about, best first, each as
    (group, named_decision): named_decision is the decision whose choice the question names (any in the history),
    or None when only the subject is named. Empty when the question names neither a subject nor a choice.
    """
    words = _tokens(query)
    scored = []
    for g in groups:
        subject_hit = _named(g["subject"], words)
        named = next((d for d in reversed(g["history"]) if _named(d["choice"], words)), None)
        alt_hit = any(_named(a, words) for d in g["history"] for a in d["alternatives"])
        score = 2 * subject_hit + 2 * (named is not None) + alt_hit
        if subject_hit or named is not None:
            scored.append((score, g["current"]["decided_at"], g, named))
    scored.sort(key=lambda x: (-x[0], -x[1]))
    if not scored:
        return []
    top = scored[0][0]
    return [(g, named) for s, _, g, named in scored if s == top]


def _day(ts, tz):
    from datetime import datetime
    return datetime.fromtimestamp(float(ts), tz).strftime("%-d %b %Y")


def _why(d):
    return "; ".join(r.rstrip(".") for r in d["reasons"]) if d["reasons"] else None


def answer(kind, query, group, named, tz):
    """The answer text for one decision group: (text, the decision it is about)."""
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
                text += (f" {other} was among the alternatives considered." if considered else
                         f" {other} is not recorded as one of the alternatives.")
        return text + later, d
    # "what"
    text = f"The decision on {subj} is {cur['choice']} (decided {_day(cur['decided_at'], tz)})."
    if named is not None and named is not cur:
        text = (f"{subj[:1].upper() + subj[1:]} was {named['choice']} from {when}; it is now {cur['choice']} "
                f"(decided {_day(cur['decided_at'], tz)}).")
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
