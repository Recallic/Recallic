"""
"Same statement, new value": two memories that say the same thing about the same subject except for one value
("AppleWorks was developed by Apple Inc." / later "AppleWorks was developed by Boeing.") — the later one replaces the
earlier. The statements are compared word by word; no list of relations. Works for any subject, third person
included, where facts.py's patterns only know a fixed set of relations. Setting: recall.supersede.

Guards against facts that legitimately hold several values, and against events:
  - the differing parts are short (a value, not a different sentence);
  - neither statement adds to the other ("also", "too", "another", "as well", "both", "either");
  - a question never replaces anything;
  - about the people in the chat (I / my / we / you ...), only "to be" statements ("My favourite food is pizza"): "I speak French" and
    "I speak Spanish" are both true, and "I went to the gym with Raj" / "with Priya" are two events;
  - (strict, the 4 Dec morning version) every statement needs "to be" and its value at the end;
  - (loose, the default) other statements may use any verb when they name their subject ("The Rolling Stones
    originates from …"; "Thanks for the kind words!" names nothing) unless they mention a time ("yesterday", "last week", ...: an event, not a fact), and the value may come first when the rest
    names one thing that has a single holder ("Shakespeare wrote Romeo and Juliet" -> "Orhan Pamuk wrote Romeo and
    Juliet"; "John Warnock is the founder of Adobe"): a creation verb or "is the <role> of", with both values names;
  - a value never contains "is / was / are": "The capital of Japan is Tokyo" and "The capital of Iran is Tehran" are
    about different subjects;
  - (value_guard, loose only) a value holds no relation: a lowercase linking word (in / of / from ...) only inside a
    name, so "Top Gun was produced in India" and "Top Gun was shot in English" are two statements.
"""
import re

_MARKER = re.compile(r"^\s*(?:\d+[.)]|[-*•])\s+")
_WORD = re.compile(r"\w+(?:['’.]\w+)*", re.U)
_BE = {"is", "was", "are", "were", "am"}
_ADDITIVE = {"also", "too", "another", "both", "either", "additionally", "plus"}
_ADDITIVE_PHRASE = re.compile(r"\bas well\b", re.I)
_FIRST_PERSON = {"i", "me", "my", "mine", "myself", "we", "us", "our", "ours", "i'm", "i've", "i'd", "i'll", "we're",
                 "we've", "i’m", "i’ve", "i’d", "i’ll", "we’re", "we’ve", "let's", "let’s",
                 "you", "your", "yours", "yourself", "you're", "you've", "you’re", "you’ve"}  # the chat's people
_TIME = {"yesterday", "today", "tonight", "tomorrow", "ago", "last", "next", "recently", "earlier", "later", "morning",
         "evening", "night", "weekend", "week", "month", "monday", "tuesday", "wednesday", "thursday", "friday",
         "saturday", "sunday"}
_CREATED = {"wrote", "written", "founded", "cofounded", "co-founded", "created", "invented", "directed", "composed",
            "painted", "designed", "discovered", "authored", "coined", "established", "sculpted", "produced"}
_LINKING = {"in", "at", "of", "from", "to", "by", "with", "for", "as", "on", "into"}
MAX_VALUE_WORDS = 8
MAX_TAIL_WORDS = 1


def _words(text, keep_case=False):
    words = _WORD.findall(_MARKER.sub("", text or ""))
    return words if keep_case else [w.lower() for w in words]


def _single_holder(shared):
    """The shared part names one thing with a single holder: a creation verb, or "is / was the <role> of"."""
    if _CREATED & set(shared):
        return True
    return any(shared[k - 1] in _BE and shared[k] == "the" and shared[k + 2] == "of" for k in range(1, len(shared) - 2))


def _value_is_a_value(cased):
    """A value holds no relation: a lowercase linking word may only sit inside a name ("University of Pisa"), so
    "produced in India" / "shot in English" are different statements, not two values of one."""
    for k, w in enumerate(cased):
        if w in _LINKING:  # lowercase only: "Of" inside a title is part of a name
            if not (0 < k < len(cased) - 1 and cased[k - 1][:1].isupper() and cased[k + 1][:1].isupper()):
                return False
    return True


def same_statement(older, newer, loose=True, value_guard=True):
    """True when `newer` restates `older` with a different value (so `older` is replaced)."""
    a, b = _words(older), _words(newer)
    if not a or not b or a == b or "?" in (older or "") or "?" in (newer or ""):  # a question states nothing
        return False
    if (_ADDITIVE & (set(a) | set(b))) or _ADDITIVE_PHRASE.search(older) or _ADDITIVE_PHRASE.search(newer):
        return False
    p = 0
    while p < min(len(a), len(b)) and a[p] == b[p]:
        p += 1
    s = 0
    while s < min(len(a), len(b)) - p and a[-1 - s] == b[-1 - s]:
        s += 1
    va, vb = a[p:len(a) - s], b[p:len(b) - s]
    if not va or not vb or len(va) > MAX_VALUE_WORDS or len(vb) > MAX_VALUE_WORDS:
        return False
    if va[0] == "and" or vb[0] == "and":  # "... nuts" vs "... nuts and eggs" adds, never replaces
        return False
    if _BE & (set(va) | set(vb)):  # a value never holds the verb: "capital of Japan is Tokyo" vs "of Iran is Tehran"
        return False
    if not loose:  # exactly the 4 Dec morning rule ("and" anywhere in the shared start or the values blocks it)
        return (s <= MAX_TAIL_WORDS and p >= 3 and bool(_BE & set(a[:p]))
                and "and" not in set(va) | set(vb) | set(a[:p]))
    if value_guard:
        ca, cb = _words(older, True), _words(newer, True)
        if not (_value_is_a_value(ca[p:len(ca) - s]) and _value_is_a_value(cb[p:len(cb) - s])):
            return False
    about_user = bool(_FIRST_PERSON & (set(a) | set(b)))
    if about_user:
        return s <= MAX_TAIL_WORDS and p >= 3 and bool(_BE & set(a[:p]))
    if _TIME & set(a[:p] + a[len(a) - s:]):
        return False
    if s <= MAX_TAIL_WORDS and p >= 3:  # value at the end, any verb, about a named subject ("Max Planck studied at")
        cased = _words(older, True)
        # "Thanks for the boost!" names nothing; a capital inside a word is a name even first or lowercase-led
        # ("R.E.M. originated in", "The iPad first went on sale in"), a capital that only starts the sentence is not
        named = (any(any(c.isupper() for c in w) for w in cased[1:p])
                 or any(c.isupper() for c in cased[0][1:]))
        return bool(_BE & set(a[:p])) or named
    if p <= 1 and s >= 3 and _single_holder(a[len(a) - s:]):  # value first ("X wrote Y" -> "Z wrote Y")
        ca, cb = _words(older, True), _words(newer, True)
        return ca[p][:1].isupper() and cb[p][:1].isupper()
    return False


def replaced_by(memories, time_of=lambda m: float(m.get("timestamp") or 0), text_of=lambda m: m.get("content") or "",
                loose=True, value_guard=True):
    """{index of a memory: index of the first later memory in the same list that replaces it}."""
    out = {}
    for i, m in enumerate(memories):
        for j, n in enumerate(memories):
            if i != j and time_of(n) > time_of(m) and same_statement(text_of(m), text_of(n), loose, value_guard):
                out[i] = j
                break
    return out


def superseded(memories, time_of=lambda m: float(m.get("timestamp") or 0), text_of=lambda m: m.get("content") or "",
               loose=True, value_guard=True):
    """Indexes of memories replaced by a later memory in the same list."""
    return set(replaced_by(memories, time_of, text_of, loose, value_guard))


_EDGE = re.compile(r"^[^\w]+|[^\w]+$", re.U)


def fold_key(text):
    """The text with case, spacing and the punctuation around words ignored: two memories with the same key say the
    same words ("The deploy key lives in ~/.ssh/k." / "the deploy key lives in  `~/.ssh/k`!"). Punctuation inside a
    word stays, so "3.5" and "35", or "v1.2" and "v12", stay different."""
    words = (_EDGE.sub("", w) for w in (text or "").lower().split())
    return " ".join(w for w in words if w)
