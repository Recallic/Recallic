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
to fix it. When nothing stored answers, recall_memory says so instead of returning near-misses.
"""
from __future__ import annotations

from typing import Optional

from haystack.tools import Tool, Toolset

from .memory_store import RecallicMemoryStore

NO_RECORD = "No stored memory answers this. Do not guess about the user's past; say you have no record of it."


def recallic_tools(store: RecallicMemoryStore, user_id: Optional[str] = None, top_k: int = 5) -> Toolset:
    """
    Two tools over `store`: recall_memory(query) and save_memory(fact).

    :param store: a RecallicMemoryStore (its key, server, agent id and mode are used).
    :param user_id: a fixed user. None: read `user_id` from the agent's state (declare it in `state_schema`).
    :param top_k: memories returned per recall.
    """

    def recall_memory(query: str, user_id: Optional[str] = user_id) -> str:
        found = store.search_memories(query=query, top_k=top_k, user_id=user_id)
        if not found:
            return NO_RECORD
        return "\n".join(f"- {m.text}" for m in found)

    def save_memory(fact: str, user_id: Optional[str] = user_id) -> str:
        out = store.add_memories(messages=[_user_message(fact)], user_id=user_id)
        status = out[0]["status"] if out else "not stored"
        return "Saved." if status == "stored" else f"Not saved again ({status})."

    from_state = {} if user_id else {"user_id": "user_id"}
    return Toolset([
        Tool(name="recall_memory",
             description="Look up what this user told you in earlier conversations (their facts, plans, preferences). "
                         "Ask a question, e.g. 'Where does the user live?'. Says so when nothing is on record.",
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
