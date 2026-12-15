"""Candidate: strip a short chat opening ("Quick question:", "Tell me,") before chain._count reads the question."""
import re, sys
sys.path.insert(0, "/Users/ayishikdas/Projects/recallix")
from backend.brain.features import chain
_OPENING = re.compile(r"^\s*(?:[A-Za-z']+[\s-]+){0,5}?[A-Za-z']+\s*[:,]\s+(?=(?:what|who|whom|whose|where|which|when|how)\b)", re.I)
orig = chain._count
def stripped(q):
    q = str(q or "")
    m = _OPENING.match(q)
    if m and not chain._DESC.search(m.group(0)):
        q = q[m.end():]
        q = q[:1].upper() + q[1:]
    return q
def count(q, pattern):
    return orig(stripped(q), pattern)
def nested_new(q): return count(q, chain._DESC_PLAIN) >= 1
