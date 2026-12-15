"""
recall.chain (LLM-free chained answering): "Who founded the company that developed Super Mario Bros.?" needs two facts,
"Super Mario Bros. was developed by Nintendo" and "Nintendo was founded by ...". Reading one memory at a time, the
reader answers with the middle of the chain ("Nintendo"). Here the question's depth is read from its wording, the facts
are followed name by name, and the answer must come from a chain of exactly that many facts, from its last fact.
Otherwise there is no answer: the middle of a chain is never given as the answer.

This module holds the pure parts (depth, names, which facts are about a name); RecallEngine._chain runs the searches.
"""
import os
import re

_JOIN = re.compile(r"\b(head) of (state|government)\b|\b(chief) (executive) (officer)\b|\b(office) of (mayor)\b", re.I)
_NOUN = r"(?:CEO|[a-z][\w-]*)"
# a descriptor stands between the relation asked and the name: "the company that developed", "the author of",
# "the band behind", "the city where", "Bobby Charlton's club"
_POSS = r"\b[A-Z][\w.-]*['’]s"   # a name's: "Bobby Charlton's club" (not "Which country's passport")
_DESC = re.compile(rf"(?:\b(?:[Tt]he|its|their|his|her)\s+(?:{_NOUN}\s+){{1,3}}?|{_POSS}\s+(?:{_NOUN}\s+){{0,2}}?{_NOUN}\s+)"
                   r"(?:of|that|who|whom|where|which|behind|whose|in which|on which|at which|from which)\b"
                   rf"|{_POSS}\s+(?:{_NOUN}\s+){{0,2}}?{_NOUN}(?=\s+{_NOUN}\b(?!\s*\?\s*$))")  # not "What is Germany's national sport?"
_CONNECTORS = {"of", "that", "who", "whom", "where", "which", "behind", "whose", "in", "on", "at", "from"}
# nouns that name a role, an act or a place in a relation, not a thing a chain passes through: "the production of
# Spirited Away", "the office of mayor in Nashville", "the seat of government of Greece", "the source of the Vistula"
_NOT_A_STEP = {"production", "design", "invention", "creation", "source", "mayoralty", "seat", "area",
               "field", "position", "role", "name", "title"}
_ENDS_WITH_RELATION = re.compile(r"\b(?!called\b)[a-z][\w-]*\s*\?\s*$")
# "What is the capital of Japan?": the first descriptor is the relation asked, not a step
_LEAD = re.compile(r"^\s*(?:what|who|where|which\s+\w+)\s+(?:is|was|are|were|serves\s+as|is\s+credited\s+as)\s+the\s+[a-z]",
                   re.I)
_LIST_MARK = re.compile(r"^\s*(?:\d+[.)]|[-*•])\s+")


def enabled(cfg):
    """recall.chain.enabled, or the RECALLIC_CHAIN environment variable when set ("1" / "true" / "on" switch it on,
    anything else off): a user of the packaged engine or local mode can opt in without editing config.yaml."""
    env = os.environ.get("RECALLIC_CHAIN")
    if env is not None and env.strip():
        return env.strip().lower() in ("1", "true", "yes", "on")
    return bool((cfg or {}).get("enabled", False))


# recall.nested_guard: the descriptors of _DESC without "a name's" ("Caroline's plans", "Melanie's family"), which in
# chats is mostly one stated fact: LoCoMo dev+test questions flagged 277 -> 101 of 1,986, multi-hop sets 1-7 still
# 552 of 610 (one-step 12 of 530)
_DESC_PLAIN = re.compile(rf"\b(?:[Tt]he|its|their|his|her)\s+(?:{_NOUN}\s+){{1,3}}?"
                         r"(?:of|that|who|whom|where|which|behind|whose|in which|on which|at which|from which)\b")


def _count(q, pattern):
    q = _JOIN.sub(lambda m: "".join(g for g in m.groups() if g).lower(), str(q or ""))
    n = 0
    for m in pattern.finditer(q):
        words = [w for w in re.findall(r"[\w-]+", m.group(0).lower()) if w not in _CONNECTORS]
        if words and words[-1] not in _NOT_A_STEP:
            n += 1
    if n and _LEAD.search(q) and not _ENDS_WITH_RELATION.search(q):
        n -= 1
    return n


# nested() only (eval/results/nested_openings_2026-12-15): a short chat opening before the question ("Quick question:",
# "Tell me,", "Do you know who ..."), contractions ("What's the capital of Morocco?") and participle steps ("the
# airline based at Dubai International Airport", "the region named after Catherine the Great")
_OPENING = re.compile(r"^\s*(?:(?:[A-Za-z'’]+[\s-]+){0,5}?[A-Za-z'’]+\s*[:,]\s+"
                      r"|(?:do\s+you\s+know|(?:can|could)\s+you\s+tell\s+me|tell\s+me|i\s+wonder)\s+)"
                      r"(?=(?:what|who|whom|whose|where|which|when|how|the)\b)", re.I)
_CONTRACTION = re.compile(r"\b(what|who|where|which)['’]s\b", re.I)
_PARTICIPLE = re.compile(rf"\b(?:[Tt]he|its|their|his|her)\s+(?:{_NOUN}\s+){{1,3}}?"
                         r"(?:based|named|located|founded|made|owned|run|led|built|written|directed|produced|released|"
                         r"developed|created|designed|headquartered|published|sung|played|coached|managed)\s+"
                         r"(?:in|at|by|after|on|from|for)\b")


def _plain_question(q):
    q = _CONTRACTION.sub(lambda m: m.group(1) + " is", str(q or ""))
    m = _OPENING.match(q)
    if m and not _DESC.search(m.group(0)):
        q = q[m.end():]
        q = q[:1].upper() + q[1:]
    return _JOIN.sub(lambda m: "".join(g for g in m.groups() if g).lower(), q)


def _nested_steps(question):
    q = _plain_question(question)
    starts = set()
    for pattern in (_DESC_PLAIN, _PARTICIPLE):
        for m in pattern.finditer(q):
            words = [w for w in re.findall(r"[\w-]+", m.group(0).lower()) if w not in _CONNECTORS]
            if pattern is _PARTICIPLE or (words and words[-1] not in _NOT_A_STEP):
                starts.add(m.start())
    n = len(starts)
    lead = _LEAD.search(q)
    if n and lead and not _ENDS_WITH_RELATION.search(q):
        # the lead's own descriptor is the relation asked ("What is the capital of ..."), or a word like "name" that
        # is no step; a lead whose descriptor was never counted ("Who is the protagonist in the movie that ...") is not
        lead_word = re.match(r"[\w-]+", q[lead.end() - 1:]).group(0).lower()
        if min(starts) <= lead.end() or lead_word in _NOT_A_STEP:
            n -= 1
    return n


def nested(question):
    """The question chains two or more facts by its wording ("Who founded the company that developed X?"), possessives
    aside: recall.nested_guard withholds the one-memory answer for such a question when no chaining is switched on."""
    return _nested_steps(question) >= 1


def depth(question):
    """How many facts the question chains: 1 + the descriptors between the relation asked and the name asked about.
    "Who founded the company that developed Super Mario Bros.?" -> 2; "What is the capital of Japan?" -> 1;
    "Of which country is the mentor of the president of Lund University a national?" -> 3."""
    return 1 + _count(question, _DESC)


def text(memory):
    """The statement without a list number ("5733. Ryzen is a microprocessor." -> "Ryzen is a microprocessor.")."""
    return _LIST_MARK.sub("", (memory or {}).get("content") or "")


# case-sensitive: "US" (the country) and "IT" are names, "us" / "i" (texting) are the people talking
_PERSONAL = re.compile(r"\b(?:I|i|I'm|i'm|I've|I'd|I'll|[Mm]e|[Mm]y|[Mm]ine|[Ww]e|[Ww]e're|us|[Oo]ur|[Yy]ou|[Yy]our|[Yy]ou're)\b"
                       r"|^\s*\[")


def is_statement(memory_text):
    """A stated fact about the world ("Nintendo was founded by ..."), not a chat turn: no recorded speaker (checked by
    the caller), no "[date] Name:" prefix, no I / we / you. Chains are only followed through these: in chats the
    names are people talking, and following them declined answerable LoCoMo questions (dev, 11 Dec 2026)."""
    return bool(memory_text) and not _PERSONAL.search(memory_text)


def mentions(term, memory_text):
    return re.search(rf"(?<!\w){re.escape(term)}(?!\w)", memory_text or "") is not None


def anchors(question, names, has_facts):
    """The names in the question that some memory mentions; a span no memory mentions is tried in parts
    ("Mayor of Mexico City" -> "Mexico City")."""
    out = []
    for a in names:
        if has_facts(a):
            out.append(a)
        else:
            out += [p for p in re.split(r"\s+(?:of|and)\s+(?:the\s+)?", a) if p != a and has_facts(p)]
    return list(dict.fromkeys(out))


def answer_in_last(answer, facts):
    """The span the reader picked comes from the chain's last fact and from no earlier one (else it read the middle)."""
    a = (answer or "").strip(" .")
    norm = lambda s: " ".join(re.findall(r"\w+", s.lower()))  # noqa: E731
    if not a or not norm(a):
        return False
    return norm(a) in norm(facts[-1]) and not any(norm(a) in norm(f) for f in facts[:-1])
