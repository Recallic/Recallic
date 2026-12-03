"""
Recallic as long-term memory for Microsoft Agent Framework agents.

    from agent_framework import Agent
    from agent_framework_recallic import RecallicContextProvider

    agent = Agent(client=..., instructions="You are a helpful assistant.",
                  context_providers=[RecallicContextProvider(api_key="rx_...")])
    session = agent.create_session()
    session.state["user_id"] = "alice"
    await agent.run("Which city did I move to?", session=session)

Before each run the provider recalls what this user said before that bears on their latest message and adds it to the
agent's instructions, each memory dated, or tells the model there is no record (so it does not guess). When Recallic
declines but found memories, they are added with a note that Recallic is not sure they answer. After the run it
stores the user's messages. Storing, searching and declining use Recallic's local models: no LLM calls for memory.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any, ClassVar

from agent_framework import AgentSession, ContextProvider, FunctionTool, Message, SessionContext
from recallic import Memory as RecallicClient

if TYPE_CHECKING:
    from agent_framework import SupportsAgentRun

DECLINE_NOTE = ("None of this user's earlier messages answers their latest message. If it depends on something "
                "they would have told you before, say you don't have a record of it rather than guess.")
HEADER = "Things this user told you before (newest facts win; use only what bears on their message):"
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


def _is_user(message: Message) -> bool:
    role = getattr(message.role, "value", message.role)
    return str(role) == "user"


def _text(message: Message) -> str:
    return (message.text or "").strip()


class RecallicContextProvider(ContextProvider):
    """
    Automatic long-term memory for an Agent Framework agent.

    api_key: a Recallic key. Role "service" acts for each user (give the user per session or run); a "user" key acts
        for itself.
    user_id: the user when the run does not name one. Per run, the provider reads `session.state["user_id"]` first,
        then the run's `options={"user": ...}`, then this.
    agent_id: Recallic agent id; each agent reads back what it wrote (and what any agent shared).
    mode: "cautious" | "cautious_lite" | "balanced" | "helpful" (None: the server's recall.mode).
    store_user_messages: store the user's messages after the run (after recalling, so a question never answers itself).
    tell_model_on_decline: when Recallic finds no memory at all, tell the model not to guess about the user's past.
    keep_on_decline: when Recallic declines but found memories, still give them to the model (dated, with a note that
        Recallic is not sure they answer the message). False: a decline gives the no-record note only.
    add_tools: also give the model `recall_memory` and `save_memory` tools for this run's user.
    """

    DEFAULT_SOURCE_ID: ClassVar[str] = "recallic"

    def __init__(self, api_key: str | None = None, *, base_url: str = "http://localhost:8000",
                 user_id: str | None = None, agent_id: str = "agent-framework", mode: str | None = None,
                 limit: int = 5, store_user_messages: bool = True, tell_model_on_decline: bool = True,
                 keep_on_decline: bool = True, add_tools: bool = False, timeout: float = 30.0,
                 client: RecallicClient | None = None,
                 source_id: str = DEFAULT_SOURCE_ID) -> None:
        super().__init__(source_id)
        if client is None and not api_key:
            raise ValueError("pass api_key (a Recallic key) or client")
        self.client = client or RecallicClient(api_key=api_key, base_url=base_url, timeout=timeout)
        self.user_id, self.agent_id, self.mode, self.limit = user_id, agent_id, mode, limit
        self.store_user_messages, self.tell_model_on_decline = store_user_messages, tell_model_on_decline
        self.keep_on_decline, self.add_tools = keep_on_decline, add_tools

    # ------------------------------------------------------------ whose memory

    def _user(self, session: AgentSession | None, context: SessionContext) -> str | None:
        uid = (session.state.get("user_id") if session is not None else None) \
            or (context.options or {}).get("user") or self.user_id
        return str(uid) if uid else None

    # ------------------------------------------------------------ hooks

    async def before_run(self, *, agent: SupportsAgentRun, session: AgentSession, context: SessionContext,
                         state: dict[str, Any]) -> None:
        """Recall on the latest user message and add the memories (or the no-record note) to the instructions."""
        user = self._user(session, context)
        if self.add_tools:
            context.extend_tools(self.source_id, self.tools(user))
        last = next((m for m in reversed(context.input_messages) if _is_user(m) and _text(m)), None)
        if last is None:
            return
        out = await asyncio.to_thread(self.client.recall, _text(last)[:2000], limit=self.limit,
                                      agent_id=self.agent_id, user_id=user, mode=self.mode,
                                      keep_on_decline=self.keep_on_decline)
        note = format_memories(out, self.limit, self.tell_model_on_decline)
        if note:
            context.extend_instructions(self.source_id, note)

    async def after_run(self, *, agent: SupportsAgentRun, session: AgentSession, context: SessionContext,
                        state: dict[str, Any]) -> None:
        """Store the user's input messages of this run."""
        if not self.store_user_messages:
            return
        texts = [_text(m)[:20000] for m in context.input_messages if _is_user(m) and _text(m)]
        if not texts:
            return
        items = [{"content": t, "metadata": {"speaker": "User", "source": "agent-framework"}} for t in texts]
        await asyncio.to_thread(self.client.store_many, items, agent_id=self.agent_id,
                                user_id=self._user(session, context))

    # ------------------------------------------------------------ tools

    def tools(self, user_id: str | None = None) -> list[FunctionTool]:
        """`recall_memory(query)` and `save_memory(fact)` for one user (default: the provider's user_id)."""
        user = user_id or self.user_id

        def recall_memory(query: str) -> str:
            out = self.client.recall(query[:2000], limit=self.limit, agent_id=self.agent_id, user_id=user,
                                     mode=self.mode, keep_on_decline=self.keep_on_decline)
            return format_memories(out, self.limit, tell_model_on_decline=True)

        def save_memory(fact: str) -> str:
            res = self.client.store(fact[:20000], agent_id=self.agent_id, user_id=user,
                                    metadata={"speaker": "User", "source": "agent-framework-tool"})
            status = res.get("status")
            return {"stored": "Saved.", "skipped_duplicate": "Already remembered."}.get(status,
                                                                                         f"Not stored ({status}).")

        return [FunctionTool(func=recall_memory, name="recall_memory",
                             description="Look up what this user told you in earlier conversations. Use for anything "
                                         "about the user's own life, plans or preferences."),
                FunctionTool(func=save_memory, name="save_memory",
                             description="Remember a fact the user told you about themselves, in their words "
                                         "(e.g. 'I moved to Pune in March').")]
