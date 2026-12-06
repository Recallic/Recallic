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
