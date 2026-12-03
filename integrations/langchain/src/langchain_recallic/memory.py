"""
Recallic as long-term memory for LangChain and LangGraph.

    from langchain.agents import create_agent
    from langchain_recallic import RecallicMiddleware

    agent = create_agent("openai:gpt-5-mini", tools=[...],
                         middleware=[RecallicMiddleware(api_key="rx_...")])
    agent.invoke({"messages": [{"role": "user", "content": "Where did I move?"}]},
                 config={"configurable": {"user_id": "alice"}})

Three ways in, all backed by the same self-hosted Recallic server and no LLM calls for memory:

* RecallicMiddleware: automatic memory for `create_agent` (LangChain 1.x, which runs on LangGraph). Before the model
  answers, it recalls what this user said before that bears on their latest message and adds it to the system
  message, or says there is no record (so the model does not guess). Then it stores the user's message.
* RecallicRetriever: a LangChain retriever (chains, RAG pipelines, any LangGraph node).
* recallic_tools(): `recall_memory` and `save_memory` tools, when the agent should decide itself.

Whose memory: `user_id=` fixed when created, or per call from the run's context (`context={"user_id": ...}` with
create_agent's context_schema, or `config={"configurable": {"user_id": ...}}`).
"""
from __future__ import annotations

import asyncio
import time
from collections import OrderedDict
from datetime import datetime, timezone
from typing import Any, Callable, List, Optional

from langchain.agents.middleware import AgentMiddleware, ModelRequest, ModelResponse
from langchain_core.callbacks import CallbackManagerForRetrieverRun
from langchain_core.documents import Document
from langchain_core.messages import AnyMessage, SystemMessage
from langchain_core.retrievers import BaseRetriever
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import BaseTool, StructuredTool
from pydantic import ConfigDict, Field, PrivateAttr
from recallic import Memory as RecallicClient

DECLINE_NOTE = ("None of this user's earlier messages answers their latest message. If it depends on something "
                "they would have told you before, say you don't have a record of it rather than guess.")
HEADER = "Things this user told you before (newest facts win; use only what bears on their message):"
VALIDITY_NOTE = "(Each memory is dated. A fact stays true until a later memory changes it.)"
NOT_SURE_NOTE = ("Recallic is not sure these answer the message: if none of them does, say you don't have a record "
                 "of it rather than guess.")


# ---------------------------------------------------------------- shared helpers

def _when(ts: Any) -> str:
    try:
        return datetime.fromtimestamp(float(ts), tz=timezone.utc).strftime("%d %b %Y")
    except (TypeError, ValueError):
        return ""


def _text(message: Any) -> str:
    content = getattr(message, "content", message)
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):  # content blocks
        return " ".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in content
                        if not isinstance(b, dict) or b.get("type") in (None, "text")).strip()
    return ""


def _is_user(message: Any) -> bool:
    return getattr(message, "type", None) == "human"


def _answered(out: dict) -> bool:
    return out.get("status") == "CONSISTENT" and bool(out.get("memories"))


def format_memories(out: dict, limit: int = 5, tell_model_on_decline: bool = True) -> str:
    """
    A recall result as text for a model: the dated memories, or the no-record note when there are none.

    A recall made with keep_on_decline=True brings back memories even when Recallic declines; they are shown, with a
    note that Recallic is not sure they answer the message.
    """
    memories = (out.get("memories") or [])[:limit]
    if not memories:
        return DECLINE_NOTE if tell_model_on_decline else ""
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


def _user_from(context: Any = None, config: Optional[dict] = None) -> Optional[str]:
    """user_id from a run's context (dict or object) or its config's `configurable`."""
    if context is not None:
        uid = context.get("user_id") if isinstance(context, dict) else getattr(context, "user_id", None)
        if uid:
            return str(uid)
    if config is None:
        try:
            from langgraph.config import get_config
            config = get_config()
        except Exception:  # outside a LangGraph run
            config = None
    uid = ((config or {}).get("configurable") or {}).get("user_id")
    return str(uid) if uid else None


class _Recallic:
    """Client plus the per-user settings every entry point shares."""

    def __init__(self, api_key: Optional[str], base_url: str, timeout: float, client: Optional[RecallicClient]):
        if client is None and not api_key:
            raise ValueError("pass api_key (a Recallic key) or client")
        self.client = client or RecallicClient(api_key=api_key, base_url=base_url, timeout=timeout)


# ---------------------------------------------------------------- middleware (create_agent / LangGraph)

class RecallicMiddleware(AgentMiddleware):
    """
    Automatic long-term memory for a LangChain `create_agent` agent.

    api_key: a Recallic key. Role "service" acts for each user (pass user_id per run); a "user" key acts for itself.
    user_id: fixed user; None reads it per run from `context` ("user_id") or `configurable` ("user_id").
    agent_id: Recallic agent id; each agent reads back what it wrote (and what any agent shared).
    mode: "cautious" | "cautious_lite" | "balanced" | "helpful" (None: the server's recall.mode).
    store_user_messages: store the user's latest message each turn, after recalling.
    tell_model_on_decline: when Recallic finds no memory at all, tell the model not to guess about the user's past.
    keep_on_decline: when Recallic declines but found memories, still give them to the model (dated, with a note that
        Recallic is not sure they answer the message). False: a decline gives the no-record note only.
    cache_seconds: a tool loop calls the model several times per turn; recall runs once per user message.
    """

    def __init__(self, api_key: Optional[str] = None, *, base_url: str = "http://localhost:8000",
                 user_id: Optional[str] = None, agent_id: str = "langchain", mode: Optional[str] = None,
                 limit: int = 5, store_user_messages: bool = True, tell_model_on_decline: bool = True,
                 keep_on_decline: bool = True, cache_seconds: float = 60.0, timeout: float = 30.0,
                 client: Optional[RecallicClient] = None):
        super().__init__()
        self._r = _Recallic(api_key, base_url, timeout, client)
        self.user_id, self.agent_id, self.mode, self.limit = user_id, agent_id, mode, limit
        self.store_user_messages, self.tell_model_on_decline = store_user_messages, tell_model_on_decline
        self.keep_on_decline, self.cache_seconds = keep_on_decline, cache_seconds
        self._notes: "OrderedDict[tuple, tuple]" = OrderedDict()  # (user, text) -> (time, note)
        self._stored: "OrderedDict[tuple, None]" = OrderedDict()

    def _user(self, request: ModelRequest) -> Optional[str]:
        if self.user_id:
            return self.user_id
        runtime = getattr(request, "runtime", None)
        return _user_from(getattr(runtime, "context", None))

    def _note(self, messages: List[AnyMessage], user: Optional[str]) -> Optional[str]:
        last = next((m for m in reversed(messages) if _is_user(m) and _text(m)), None)
        if last is None:
            return None
        text = _text(last)
        key, now = (user, text), time.monotonic()
        hit = self._notes.get(key)
        if hit and now - hit[0] < self.cache_seconds:
            return hit[1]
        out = self._r.client.recall(text[:2000], limit=self.limit, agent_id=self.agent_id, user_id=user,
                                    mode=self.mode, keep_on_decline=self.keep_on_decline)
        note = format_memories(out, self.limit, self.tell_model_on_decline)
        self._notes[key] = (now, note)
        while len(self._notes) > 1000:
            self._notes.popitem(last=False)
        if self.store_user_messages and key not in self._stored:  # after recalling: the question must not answer itself
            self._r.client.store(text[:20000], agent_id=self.agent_id, user_id=user,
                                 metadata={"speaker": "User", "source": "langchain"})
            self._stored[key] = None
            while len(self._stored) > 10000:
                self._stored.popitem(last=False)
        return note

    @staticmethod
    def _with_note(request: ModelRequest, note: Optional[str]) -> ModelRequest:
        if not note:
            return request
        base = request.system_message
        if base is not None and _text(base):
            return request.override(system_message=SystemMessage(content=f"{_text(base)}\n\n{note}"))
        return request.override(system_message=SystemMessage(content=note))

    def wrap_model_call(self, request: ModelRequest, handler: Callable[[ModelRequest], ModelResponse]) -> ModelResponse:
        return handler(self._with_note(request, self._note(request.messages, self._user(request))))

    async def awrap_model_call(self, request: ModelRequest, handler: Callable) -> ModelResponse:
        note = await asyncio.to_thread(self._note, request.messages, self._user(request))
        return await handler(self._with_note(request, note))


# ---------------------------------------------------------------- retriever

class RecallicRetriever(BaseRetriever):
    """
    A LangChain retriever over one user's Recallic memories.

    Returns the recalled memories as Documents (metadata: id, timestamp, score, agent_id). When Recallic finds no
    memory that answers the query it returns an empty list; it does not hand back near-misses.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    api_key: Optional[str] = Field(default=None, exclude=True, repr=False)
    base_url: str = "http://localhost:8000"
    user_id: Optional[str] = None
    agent_id: str = "langchain"
    mode: Optional[str] = None
    k: int = 5
    timeout: float = 30.0
    client: Optional[Any] = Field(default=None, exclude=True, repr=False)
    _r: Any = PrivateAttr()

    def model_post_init(self, __context: Any) -> None:
        self._r = _Recallic(self.api_key, self.base_url, self.timeout, self.client)

    def _get_relevant_documents(self, query: str, *, run_manager: CallbackManagerForRetrieverRun,
                                **kwargs: Any) -> List[Document]:
        user = kwargs.get("user_id") or self.user_id or _user_from()
        out = self._r.client.recall(query[:2000], limit=self.k, agent_id=self.agent_id, user_id=user, mode=self.mode)
        if not _answered(out):
            return []
        return [Document(page_content=m.get("content_resolved") or m.get("content", ""),
                         metadata={"id": m.get("id"), "timestamp": m.get("timestamp"), "score": m.get("score"),
                                   "agent_id": m.get("agent_id"), "source": "recallic"})
                for m in out["memories"][: self.k]]


# ---------------------------------------------------------------- tools

def recallic_tools(api_key: Optional[str] = None, *, base_url: str = "http://localhost:8000",
                   user_id: Optional[str] = None, agent_id: str = "langchain", mode: Optional[str] = None,
                   limit: int = 5, timeout: float = 30.0, client: Optional[RecallicClient] = None,
                   keep_on_decline: bool = True) -> List[BaseTool]:
    """
    `recall_memory(query)` and `save_memory(fact)` tools. The user is `user_id`, or read per run from the run's
    `configurable` ("user_id"). recall_memory answers "no record" when Recallic finds nothing; when it declines but
    found memories (keep_on_decline), it returns them dated, with a note that Recallic is not sure they answer.
    """
    r = _Recallic(api_key, base_url, timeout, client)

    def _uid(config: Optional[RunnableConfig]) -> Optional[str]:
        return user_id or _user_from(config=dict(config) if config else None)

    def recall_memory(query: str, config: RunnableConfig) -> str:
        out = r.client.recall(query[:2000], limit=limit, agent_id=agent_id, user_id=_uid(config), mode=mode,
                              keep_on_decline=keep_on_decline)
        return format_memories(out, limit, tell_model_on_decline=True)

    def save_memory(fact: str, config: RunnableConfig) -> str:
        res = r.client.store(fact[:20000], agent_id=agent_id, user_id=_uid(config),
                             metadata={"speaker": "User", "source": "langchain-tool"})
        status = res.get("status")
        return {"stored": "Saved.", "skipped_duplicate": "Already remembered."}.get(status, f"Not stored ({status}).")

    return [
        StructuredTool.from_function(recall_memory, name="recall_memory",
                                     description="Look up what this user told you in earlier conversations. "
                                                 "Use for anything about the user's own life, plans or preferences."),
        StructuredTool.from_function(save_memory, name="save_memory",
                                     description="Remember a fact the user told you about themselves, in their words "
                                                 "(e.g. 'I moved to Pune in March')."),
    ]
