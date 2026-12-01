"""
The text a memory is embedded under (memory.index_key). By default it is the message itself. Each option adds
what the message leaves implicit, so a question phrased differently from the message still finds it (the
"key expansion" idea in the LongMemEval paper, arXiv 2410.10813, there with LLM-written facts; here only with what
store already derives, no LLM):

  speaker  first-person statements rewritten with the recorded speaker ("I adopted a puppy" said by Melanie ->
           "Melanie: Melanie adopted a puppy"), so "What did Melanie adopt?" is close in meaning. Not for a speaker
           who is the asker (user / human / me): their "I" already matches "my" questions.
  dates    relative dates resolved inline ("yesterday [7 May 2023]").
  facts    the rule-extracted facts, one per line ("sister mira: a pediatrician in Goa").

Only the embedding changes: the stored text, full-text search and everything shown to a caller stay the message
itself. Memories embedded later from their text alone (backfill after a model switch, the per-query backfill of
memories with no embedding) get the plain key.
"""
import re

from backend import settings
from backend.brain.features import dates as date_resolution
from backend.brain.features.query import resolve_first_person

_ASKERS = {"user", "human", "me"}


def config():
    c = settings.get("memory.index_key", {}) or {}
    return {k: bool(c.get(k, False)) for k in ("speaker", "dates", "facts")}


def enabled():
    return any(config().values())


def build(message, speaker=None, slots=(), dates=None, cfg=None):
    """The text to embed for `message` (unchanged when every option is off)."""
    cfg = cfg or config()
    text = message
    if cfg["dates"] and dates:
        text = date_resolution.annotate(text, dates)
    if cfg["speaker"] and speaker and speaker.strip().lower() not in _ASKERS:
        text = resolve_first_person(text, speaker)
        sp = speaker.strip()
        # name the speaker unless the text already does ("Melanie ..." or "[date] Melanie: ...")
        if not re.match(r"^\s*(?:\[[^\]]*\]\s*)?" + re.escape(sp) + r"\b", text, re.I):
            text = f"{sp}: {text}"
    if cfg["facts"]:
        lines = []
        for s in slots or ():
            rel, value = str(s.get("relation") or "").replace("_", " ").strip(), str(s.get("value") or "").strip()
            if rel and value:
                lines.append(f"{rel}: {value}")
        if lines:
            text = text + "\n" + "\n".join(dict.fromkeys(lines))
    return text
