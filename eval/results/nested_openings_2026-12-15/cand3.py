"""Candidate 3 (README round 2): candidate 2 + participle steps ("the airline based at X", "the region named after Y")
+ the one-step lead is only taken off when the first counted descriptor is the lead's own."""
import re, sys
sys.path.insert(0, "/Users/ayishikdas/Projects/recallix")
from backend.brain.features import chain
from cand2 import stripped
_PART = re.compile(rf"\b(?:[Tt]he|its|their|his|her)\s+(?:{chain._NOUN}\s+){{1,3}}?"
                   r"(?:based|named|located|founded|made|owned|run|led|built|written|directed|produced|released|"
                   r"developed|created|designed|headquartered|published|sung|played|coached|managed)\s+"
                   r"(?:in|at|by|after|on|from|for)\b")
def count(q, pattern):
    q = chain._JOIN.sub(lambda m: "".join(g for g in m.groups() if g).lower(), stripped(q))
    starts = []
    for pat in (pattern, _PART):
        for m in pat.finditer(q):
            words = [w for w in re.findall(r"[\w-]+", m.group(0).lower()) if w not in chain._CONNECTORS]
            if pat is _PART or (words and words[-1] not in chain._NOT_A_STEP):
                starts.append(m.start())
    n = len(set(starts))
    lead = chain._LEAD.search(q)
    lead_word = re.match(r"[\w-]+", q[lead.end() - 1:]).group(0).lower() if lead else ""
    lead_is_own = lead and (min(starts, default=len(q)) <= lead.end() or lead_word in chain._NOT_A_STEP)
    if n and lead_is_own and not chain._ENDS_WITH_RELATION.search(q):
        n -= 1
    return n
def nested_new(q): return count(q, chain._DESC_PLAIN) >= 1
