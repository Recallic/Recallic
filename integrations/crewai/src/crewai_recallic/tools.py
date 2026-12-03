"""
Recallic as long-term memory for CrewAI agents, as two tools.

    from crewai import Agent
    from crewai_recallic import recallic_tools

    agent = Agent(role="Assistant", goal="...", backstory="...",
                  tools=recallic_tools(api_key="rx_...", user_id="alice"))

* RecallicRecallTool (`recall_memory`): what this user said before that bears on the query, each memory dated, or a
  note that there is no record (so the agent does not guess). When Recallic declines but found memories, they come
  with a note that Recallic is not sure they answer.
* RecallicSaveTool (`save_memory`): stores a fact the user told the agent.

Why tools and not a CrewAI memory backend: CrewAI's memory storage receives records the crew has already embedded
and scoped with its own LLM. Recallic embeds, scopes and decides what answers a question itself, without an LLM, so
it plugs in as tools the agent calls.

Whose memory: CrewAI passes no per-run context to a tool, so each tool instance is fixed to one `user_id`. Make the
tools per user (per request) in a multi-user app.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any, List, Optional, Type

from crewai.tools import BaseTool
from pydantic import BaseModel, ConfigDict, Field, PrivateAttr
from recallic import Memory as RecallicClient

DECLINE_NOTE = ("No stored memory of this user answers this. If it depends on something they would have told you "
                "before, say you don't have a record of it rather than guess about their past.")
HEADER = "Things this user told you before (newest facts win; use only what bears on the question):"
VALIDITY_NOTE = "(Each memory is dated. A fact stays true until a later memory changes it.)"
NOT_SURE_NOTE = ("Recallic is not sure these answer the message: if none of them does, say you don't have a record "
                 "of it rather than guess.")


def _when(ts: Any) -> str:
    try:
        return datetime.fromtimestamp(float(ts), tz=timezone.utc).strftime("%d %b %Y")
    except (TypeError, ValueError):
        return ""


def _answered(out: dict) -> bool:
    return out.get("status") == "CONSISTENT" and bool(out.get("memories"))


def format_memories(out: dict, limit: int = 5) -> str:
    """
    A Recallic recall result as text for an agent: the dated memories, or the no-record note when there are none.

    A recall made with keep_on_decline=True brings back memories even when Recallic declines; they are shown, with a
    note that Recallic is not sure they answer the message.
    """
    memories = (out.get("memories") or [])[:limit]
    if not memories:
        return DECLINE_NOTE
    lines = [HEADER, VALIDITY_NOTE]
    for m in memories:
        when = _when(m.get("timestamp"))
        lines.append(f"- {('[' + when + '] ') if when else ''}{m.get('content_resolved') or m.get('content', '')}")
    computed = out.get("computed_answer")
    if computed and computed.get("text"):
        lines.append(f"Worked out from these memories: {computed['text']} "
                     f"({(out.get('receipt') or {}).get('computed', '')}).")
    if out.get("status") != "CONSISTENT":
        lines.append(NOT_SURE_NOTE)
    return "\n".join(lines)


def _no_cache(_args: Any = None, _result: Any = None) -> bool:
    """Memory changes during a run (a save, then a recall), so tool results are never cached."""
    return False


class RecallInput(BaseModel):
    query: str = Field(..., description="What to look up about the user, e.g. 'Which city did I move to?'")


class SaveInput(BaseModel):
    fact: str = Field(..., description="The fact the user told you, in their words, e.g. 'I moved to Pune in March.'")


class _RecallicTool(BaseTool):
    """Connection and user settings shared by both tools."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    api_key: Optional[str] = Field(default=None, exclude=True, repr=False)
    base_url: str = "http://localhost:8000"
    user_id: Optional[str] = None
    agent_id: str = "crewai"
    timeout: float = 30.0
    client: Optional[Any] = Field(default=None, exclude=True, repr=False)
    _client: Any = PrivateAttr(default=None)

    def model_post_init(self, __context: Any) -> None:
        super().model_post_init(__context)
        if "cache_function" not in self.model_fields_set:
            self.cache_function = _no_cache
        if self.client is None and not self.api_key:
            raise ValueError("pass api_key (a Recallic key) or client")
        self._client = self.client or RecallicClient(api_key=self.api_key, base_url=self.base_url,
                                                     timeout=self.timeout)


class RecallicRecallTool(_RecallicTool):
    """
    Looks up what this user told the agent before.

    Returns the memories that bear on the query, dated, or, when Recallic finds none, a note telling the agent there
    is no record and not to guess. keep_on_decline (default True): when Recallic declines but found memories, return
    them with a note that Recallic is not sure they answer; False returns the no-record note instead.
    """

    name: str = "recall_memory"
    description: str = ("Look up what this user told you in earlier conversations. Use it for anything about the "
                        "user's own life, plans or preferences before answering.")
    args_schema: Type[BaseModel] = RecallInput
    mode: Optional[str] = None
    limit: int = 5
    keep_on_decline: bool = True

    def _run(self, query: str) -> str:
        out = self._client.recall(query[:2000], limit=self.limit, agent_id=self.agent_id, user_id=self.user_id,
                                  mode=self.mode, keep_on_decline=self.keep_on_decline)
        return format_memories(out, self.limit)

    async def _arun(self, query: str) -> str:
        return await asyncio.to_thread(self._run, query)


class RecallicSaveTool(_RecallicTool):
    """Stores a fact the user told the agent, so later runs (and other crews with the same agent_id) can recall it."""

    name: str = "save_memory"
    description: str = ("Remember a fact the user told you about themselves, in their words "
                        "(e.g. 'I moved to Pune in March').")
    args_schema: Type[BaseModel] = SaveInput
    memory_type: str = "private"

    def _run(self, fact: str) -> str:
        res = self._client.store(fact[:20000], agent_id=self.agent_id, memory_type=self.memory_type,
                                 user_id=self.user_id, metadata={"speaker": "User", "source": "crewai-tool"})
        status = res.get("status")
        return {"stored": "Saved.", "skipped_duplicate": "Already remembered."}.get(status, f"Not stored ({status}).")

    async def _arun(self, fact: str) -> str:
        return await asyncio.to_thread(self._run, fact)


def recallic_tools(api_key: Optional[str] = None, *, user_id: Optional[str] = None,
                   base_url: str = "http://localhost:8000", agent_id: str = "crewai", mode: Optional[str] = None,
                   limit: int = 5, timeout: float = 30.0, client: Optional[RecallicClient] = None,
                   keep_on_decline: bool = True) -> List[BaseTool]:
    """`recall_memory` and `save_memory` for one user, sharing one Recallic client."""
    if client is None:
        if not api_key:
            raise ValueError("pass api_key (a Recallic key) or client")
        client = RecallicClient(api_key=api_key, base_url=base_url, timeout=timeout)
    common = dict(api_key=api_key, base_url=base_url, user_id=user_id, agent_id=agent_id, timeout=timeout,
                  client=client)
    return [RecallicRecallTool(mode=mode, limit=limit, keep_on_decline=keep_on_decline, **common),
            RecallicSaveTool(**common)]
