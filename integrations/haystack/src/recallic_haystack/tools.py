"""
recallic_tools: Recallic memory as tools for Haystack's core Agent (haystack.components.agents.Agent, Haystack 2.x
and 3.x). The agent decides when to look something up (recall_memory) and when to keep something (save_memory).

    from haystack.components.agents import Agent
    from recallic_haystack import RecallicMemoryStore, recallic_tools

    store = RecallicMemoryStore()                                   # RECALLIC_API_KEY: a "service" key
    agent = Agent(chat_generator=..., tools=recallic_tools(store),
                  state_schema={"user_id": {"type": str}})          # the user comes from each run
    agent.run(messages=[ChatMessage.from_user("Where did I move?")], user_id="alice")

The user id is read from the agent's state (`user_id`), so one agent serves every user; or pass `user_id=` here
to fix it. recall_memory returns the dated memories it found; when Recallic is not sure they answer (a decline kept
with keep_on_decline, on by default) it says so, and when nothing comes back it says there is no record.
The memory store (RecallicMemoryStore.search_memories) is unchanged: it still returns nothing on a decline.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from haystack.tools import Tool, Toolset

from .memory_store import RecallicMemoryStore

NO_RECORD = "No stored memory answers this. Do not guess about the user's past; say you have no record of it."
HEADER = "Things this user told you before (newest facts win; use only what bears on their message):"
VALIDITY = "(Each memory is dated. A fact stays true until a later memory changes it.)"
NOT_SURE = ("Recallic is not sure these answer the message: if none of them does, say you don't have a record of it "
            "rather than guess.")


def _when(ts: Any) -> str:
    try:
        return datetime.fromtimestamp(float(ts), tz=timezone.utc).strftime("%d %b %Y")
    except (TypeError, ValueError, OverflowError, OSError):
        return ""


def format_recall(out: dict, top_k: int = 5) -> str:
    """A Recallic recall result as text for the model: the dated memories (with a "not sure" note when Recallic
    declined), or NO_RECORD when none came back."""
    memories = (out.get("memories") or [])[:top_k]
    if not memories:
        return NO_RECORD
    lines = [HEADER, VALIDITY]
    for m in memories:
        when = _when(m.get("timestamp"))
        lines.append(f"- {('[' + when + '] ') if when else ''}{m.get('content_resolved') or m.get('content', '')}")
    computed = out.get("computed_answer")
    if computed and computed.get("text"):
        lines.append(f"Worked out from these memories: {computed['text']} ({(out.get('receipt') or {}).get('computed', '')}).")
    if out.get("status") != "CONSISTENT":
        lines.append(NOT_SURE)
    return "\n".join(lines)


def recallic_tools(store: RecallicMemoryStore, user_id: Optional[str] = None, top_k: int = 5,
                   keep_on_decline: bool = True) -> Toolset:
    """
    Two tools over `store`: recall_memory(query) and save_memory(fact).

    :param store: a RecallicMemoryStore (its key, server, agent id and mode are used).
    :param user_id: a fixed user. None: read `user_id` from the agent's state (declare it in `state_schema`).
    :param top_k: memories returned per recall.
    :param keep_on_decline: True (default): when Recallic is not sure its memories answer, recall_memory still
        returns them with a "not sure" note. False: it returns only the no-record note then.
    """

    def recall_memory(query: str, user_id: Optional[str] = user_id) -> str:
        out = store.memory.recall(query[:2000], limit=top_k, agent_id=store.agent_id, user_id=user_id, mode=store.mode,
                                  keep_on_decline=keep_on_decline)
        return format_recall(out or {}, top_k)

    def save_memory(fact: str, user_id: Optional[str] = user_id) -> str:
        out = store.add_memories(messages=[_user_message(fact)], user_id=user_id)
        status = out[0]["status"] if out else "not stored"
        return "Saved." if status == "stored" else f"Not saved again ({status})."

    from_state = {} if user_id else {"user_id": "user_id"}
    return Toolset([
        Tool(name="recall_memory",
             description="Look up what this user told you in earlier conversations (their facts, plans, preferences). "
                         "Ask a question, e.g. 'Where does the user live?'. Memories are dated; says so when "
                         "Recallic is not sure they answer, or when nothing is on record.",
             parameters={"type": "object", "properties": {"query": {"type": "string", "description": "The question."}},
                         "required": ["query"]},
             function=recall_memory, inputs_from_state=from_state),
        Tool(name="save_memory",
             description="Keep a fact the user stated about themselves for later conversations, in their own words.",
             parameters={"type": "object", "properties": {"fact": {"type": "string", "description": "The fact."}},
                         "required": ["fact"]},
             function=save_memory, inputs_from_state=from_state),
    ])


def _user_message(text):
    from haystack.dataclasses import ChatMessage
    return ChatMessage.from_user(text)
