"""
Recalled memories as context for an LLM, and the combined answer (Recallic's measured setup for an AI).

    from recallic import Memory
    mem = Memory(api_key=...)
    text = mem.context("Where do I live?")                       # ready to put in a prompt
    res = mem.answer("Where do I live?", llm=my_llm)             # my_llm(system, user) -> str
    res["answer"], res["source"]                                  # "llm", "recallic" or "none"

What it does, measured on facts that change over time (held-out test, 71 questions, gpt-4o-mini; Recallic's
eval/results/mem0_comparison/asof-fresh4-2026-12-03): the recall keeps its memories even when Recallic's own check
declines (`keep_on_decline`), every memory is dated, and the context says a fact stays true until a later memory
changes it. `answer()` asks your LLM first and, when it says it does not know, uses Recallic's own checked answer if
its reader is confident (margin >= 0). Correct / wrong of 71: answer() 61 / 2, context() with your LLM 53 / 1.
"""
import re
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Optional

VALIDITY = "(Each memory is dated. A fact stays true until a later memory changes it.)"
HEADER = "Things this user told you before (newest facts win; use only what bears on their message):"
UNSURE_NOTE = ("Recallic is not sure these answer the message: if none of them does, say you don't have a record "
               "of it rather than guess.")
NO_RECORD = ("None of this user's earlier messages answers their latest message. If it depends on something they "
             "would have told you before, say you don't have a record of it rather than guess.")
ANSWER_SYSTEM = ("You answer questions about a user's conversations using only the memories provided. If the memories "
                 "do not contain the answer, reply exactly: I don't know. Otherwise answer in a short phrase.")
MIN_MARGIN = 0.0  # Recallic's own answer is used when the LLM declines and the reader's margin is at least this

_DECLINES = re.compile(r"\s*(?:i (?:don'?t|do not) know|i (?:don'?t|do not) have (?:a |any )?record|unknown\b)", re.I)


def _zone(name: Optional[str]):
    """The zone a recall says its dates are in (server `time.zone`); UTC for older servers or an unknown name."""
    if not name or str(name).upper() in ("UTC", "Z", "ETC/UTC"):
        return timezone.utc
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(str(name))
    except Exception:  # no tz database (e.g. Windows without tzdata): UTC, as before
        return timezone.utc


def _when(ts: Any, zone: Optional[str] = None, fmt: str = "%d %b %Y") -> str:
    try:
        return datetime.fromtimestamp(float(ts), tz=_zone(zone)).strftime(fmt)
    except (TypeError, ValueError, OverflowError, OSError):
        return ""


def memory_notes(m: Dict[str, Any], zone: Optional[str] = None, ids: bool = False) -> str:
    """What the engine noticed about a memory, as text after it: a later memory that may replace it
    (recall.supersede.mark_loose) and the same words said again (recall.fold_duplicates). Empty when neither."""
    out = ""
    newer = m.get("may_be_replaced_by")
    if isinstance(newer, dict) and newer.get("id") is not None:
        when = _when(newer.get("timestamp"), zone)
        if ids:
            out += f" (a later memory may replace this: memory {newer['id']}{(', ' + when) if when else ''})"
        else:
            out += f" (a later memory{(' from ' + when) if when else ''} may replace this)"
    rep = m.get("repeats")
    if isinstance(rep, dict) and rep.get("ids"):
        when = _when(rep.get("last_said"), zone)
        out += f" (said {len(rep['ids']) + 1} times{(', last ' + when) if when else ''})"
    return out


def format_context(out: Dict[str, Any], limit: int = 10, header: str = HEADER) -> str:
    """A recall result (ideally made with keep_on_decline=True) as text for an LLM."""
    memories = (out or {}).get("memories") or []
    if not memories:
        return NO_RECORD
    lines = [header, VALIDITY]
    for m in memories[:limit]:
        when = _when(m.get("timestamp"), out.get("timezone"))
        lines.append(f"- {('[' + when + '] ') if when else ''}{m.get('content_resolved') or m.get('content', '')}"
                     f"{memory_notes(m, out.get('timezone'))}")
    computed = out.get("computed_answer")
    if computed and computed.get("text"):
        lines.append(f"Worked out from these memories: {computed['text']} "
                     f"({(out.get('receipt') or {}).get('computed', '')}).")
    if out.get("status") != "CONSISTENT":
        lines.append(UNSURE_NOTE)
    return "\n".join(lines)


def _answer_prompt_memories(out: Dict[str, Any], limit: int) -> str:
    """The exact memory block measured with ANSWER_SYSTEM (the benchmark's answer prompt)."""
    lines = []
    for m in ((out or {}).get("memories") or [])[:limit]:
        day = _when(m.get("timestamp"), out.get("timezone"), "%Y-%m-%d")
        lines.append(f"- {('[' + day + '] ') if day else ''}{m.get('content_resolved') or m.get('content', '')}")
    return "Memories:\n" + (VALIDITY + "\n" + "\n".join(lines) if lines else "(none)")


def llm_declined(text: Optional[str]) -> bool:
    """The LLM's reply says it does not know."""
    return not (text or "").strip() or bool(_DECLINES.match(text or ""))


def recallic_answer(out: Dict[str, Any], min_margin: float = MIN_MARGIN) -> Optional[str]:
    """Recallic's own checked answer, when recall answered and its reader is confident enough."""
    ans = (out or {}).get("answer") or {}
    if (out or {}).get("status") != "CONSISTENT" or not ans.get("text"):
        return None
    margin = ans.get("margin")
    return ans["text"] if margin is not None and float(margin) >= min_margin else None


def combine(llm_text: Optional[str], out: Dict[str, Any], min_margin: float = MIN_MARGIN) -> Dict[str, Any]:
    """The LLM's answer; if it declined, Recallic's own confident answer; else no answer."""
    if not llm_declined(llm_text):
        return {"answer": llm_text.strip(), "source": "llm"}
    own = recallic_answer(out, min_margin)
    if own:
        return {"answer": own, "source": "recallic"}
    return {"answer": None, "source": "none"}


def answer(memory: Any, question: str, llm: Callable[[str, str], str], limit: int = 10,
           min_margin: float = MIN_MARGIN, system: str = ANSWER_SYSTEM, **recall_kwargs: Any) -> Dict[str, Any]:
    """recall (keep_on_decline) -> llm(system, user) -> combine. Returns {"answer", "source", "llm_answer", "recall"}."""
    out = memory.recall(question, limit=limit, keep_on_decline=True, **recall_kwargs)
    if not out.get("memories"):  # nothing recalled: no LLM call (as measured)
        return {"answer": None, "source": "none", "llm_answer": None, "recall": out}
    user = f"{_answer_prompt_memories(out, limit)}\n\nQuestion: {question}\nAnswer:"
    text = llm(system, user)
    return {**combine(text, out, min_margin), "llm_answer": text, "recall": out}
