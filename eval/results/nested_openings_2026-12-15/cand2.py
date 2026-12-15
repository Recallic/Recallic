"""Candidate 2 (README round 2): candidate 1 + contractions + unpunctuated openings."""
import re, sys
sys.path.insert(0, "/Users/ayishikdas/Projects/recallix")
from backend.brain.features import chain
_OPENING = re.compile(r"^\s*(?:(?:[A-Za-z'’]+[\s-]+){0,5}?[A-Za-z'’]+\s*[:,]\s+"
                      r"|(?:do\s+you\s+know|(?:can|could)\s+you\s+tell\s+me|tell\s+me|i\s+wonder)\s+)"
                      r"(?=(?:what|who|whom|whose|where|which|when|how|the)\b)", re.I)
_CONTR = re.compile(r"\b(what|who|where|which)['’]s\b", re.I)
orig = chain._count
def stripped(q):
    q = _CONTR.sub(lambda m: m.group(1) + " is", str(q or ""))
    m = _OPENING.match(q)
    if m and not chain._DESC.search(m.group(0)):
        q = q[m.end():]
        q = q[:1].upper() + q[1:]
    return q
def count(q, pattern):
    return orig(stripped(q), pattern)
def nested_new(q): return count(q, chain._DESC_PLAIN) >= 1
