"""
"Same statement, new value": two memories that say the same thing about the same subject except for the value at the
end ("AppleWorks was developed by Apple Inc." / later "AppleWorks was developed by Boeing.") — the later one replaces
the earlier. No relation vocabulary: the statements are compared word by word. Works for any subject, third person
included, where facts.py's patterns only know a fixed set of relations. Experimental (recall.supersede, off).

Guards against facts that legitimately hold several values ("I speak French" / "I speak Spanish"):
  - the shared start must state a fact, not an event: it has a form of "to be" (is / was / are / were / am), so
    "Anna is married to Raj" counts but "I went to the gym with Raj" does not, and it is at least three words;
  - the differing parts are short (a value, not a different sentence) and sit at the end;
  - neither statement adds to the other ("also", "too", "another", "as well", "and").
"""
import re

_MARKER = re.compile(r"^\s*(?:\d+[.)]|[-*•])\s+")
_WORD = re.compile(r"\w+(?:['’.]\w+)*", re.U)
_BE = {"is", "was", "are", "were", "am"}
_ADDITIVE = {"also", "too", "another", "and", "both", "either", "additionally", "plus"}
_ADDITIVE_PHRASE = re.compile(r"\bas well\b", re.I)
MAX_VALUE_WORDS = 8
MAX_TAIL_WORDS = 1


def _words(text):
    return [w.lower() for w in _WORD.findall(_MARKER.sub("", text or ""))]


def same_statement(older, newer):
    """True when `newer` restates `older` with a different value (so `older` is replaced)."""
    a, b = _words(older), _words(newer)
    if not a or not b or a == b:
        return False
    p = 0
    while p < min(len(a), len(b)) and a[p] == b[p]:
        p += 1
    s = 0
    while s < min(len(a), len(b)) - p and a[-1 - s] == b[-1 - s]:
        s += 1
    va, vb = a[p:len(a) - s], b[p:len(b) - s]
    if not va or not vb or len(va) > MAX_VALUE_WORDS or len(vb) > MAX_VALUE_WORDS or s > MAX_TAIL_WORDS:
        return False
    if p < 3 or not (_BE & set(a[:p])):
        return False
    if _ADDITIVE & (set(va) | set(vb) | set(a[:p])) or _ADDITIVE_PHRASE.search(older) or _ADDITIVE_PHRASE.search(newer):
        return False
    return True


def superseded(memories, time_of=lambda m: float(m.get("timestamp") or 0), text_of=lambda m: m.get("content") or ""):
    """Indexes of memories replaced by a later memory in the same list."""
    out = set()
    for i, m in enumerate(memories):
        for j, n in enumerate(memories):
            if i != j and time_of(n) > time_of(m) and same_statement(text_of(m), text_of(n)):
                out.add(i)
                break
    return out
