"""
Recallic as long-term memory for Pydantic AI agents, as a capability.

    from pydantic_ai import Agent
    from recallic_pydantic_ai import RecallicMemory

    agent = Agent("openai:gpt-5-mini", deps_type=str, capabilities=[RecallicMemory(api_key="rx_...")])
    agent.run_sync("Which city did I move to?", deps="alice")

At the start of each run the capability recalls what this user said before that bears on their prompt and puts it in
front of the model, before the prompt, as data, each memory dated. When Recallic declines but found memories, they
come with a note that Recallic is not sure they answer; when it finds nothing, it tells the model there is no record
(so it does not guess). Then it stores the prompt. Storing, searching and declining use Recallic's local models: no
LLM calls for memory.
"""
from __future__ import annotations

import asyncio
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from functools import cached_property
from typing import Any

from pydantic_ai import ModelRequestContext, RunContext
from pydantic_ai.capabilities import AbstractCapability
from pydantic_ai.messages import (DataCapabilityPart, InstructionCapabilityPart, OperatorSource, OperatorText,
                                  UserSource)
from pydantic_ai.toolsets import FunctionToolset
from recallic import Memory as RecallicClient

DECLINE_NOTE = ("None of this user's earlier messages answers their latest message. If it depends on something "
                "they would have told you before, say you don't have a record of it rather than guess.")
HEADER = "Things this user told you before (newest facts win; use only what bears on their message):"
VALIDITY_NOTE = "(Each memory is dated. A fact stays true until a later memory changes it.)"
NOT_SURE_NOTE = ("Recallic is not sure these answer the message: if none of them does, say you don't have a record "
                 "of it rather than guess.")


@dataclass(repr=False, kw_only=True)
class RecalledMemoriesPart(
    DataCapabilityPart[str],
    namespace="recallic",
    name="memories",
    tag="user_memories",
    note=("The accompanying {frame} holds things this user told you in earlier conversations, found by Recallic for "
          "their message. Newest facts win; use only what bears on their message."),
):
    """Memories Recallic recalled for the user's prompt. The user wrote them, so they carry user authority."""


@dataclass(repr=False, kw_only=True)
class NoRecordPart(InstructionCapabilityPart, namespace="recallic", name="no_record"):
    """Recallic found no memory that answers the user's prompt."""


# ---------------------------------------------------------------- shared helpers

def _when(ts: Any) -> str:
    try:
        return datetime.fromtimestamp(float(ts), tz=timezone.utc).strftime("%d %b %Y")
    except (TypeError, ValueError):
        return ""


def _lines(out: dict, limit: int) -> list[str]:
    """The dated memories (with the validity note, any worked-out result and, on a decline, the "not sure" note)."""
    memories = (out.get("memories") or [])[:limit]
    if not memories:
        return []
    lines = [VALIDITY_NOTE]
    for m in memories:
        when = _when(m.get("timestamp"))
        lines.append(f"- {('[' + when + '] ') if when else ''}{m.get('content_resolved') or m.get('content', '')}")
    computed = out.get("computed_answer")
    if computed and computed.get("text"):
        lines.append(f"Worked out from these memories: {computed['text']} "
                     f"({(out.get('receipt') or {}).get('computed', '')}).")
    if out.get("status") != "CONSISTENT":
        lines.append(NOT_SURE_NOTE)
    return lines


def format_memories(out: dict, limit: int = 5, tell_model_on_decline: bool = True) -> str:
    """
    A recall result as text for a model: the dated memories, or the no-record note when there are none.

    A recall made with keep_on_decline=True brings back memories even when Recallic declines; they are shown, with a
    note that Recallic is not sure they answer the message.
    """
    lines = _lines(out, limit)
    if not lines:
        return DECLINE_NOTE if tell_model_on_decline else ""
    return "\n".join([HEADER, *lines])


def user_from_deps(deps: Any) -> str | None:
    """The user id in a run's deps: the deps themselves if a string, else `deps["user_id"]` or `deps.user_id`."""
    if deps is None:
        return None
    if isinstance(deps, str):
        return deps or None
    uid = deps.get("user_id") if isinstance(deps, dict) else getattr(deps, "user_id", None)
    return str(uid) if uid else None


def _prompt_text(prompt: Any) -> str:
    if isinstance(prompt, str):
        return prompt.strip()
    if prompt:
        return " ".join(p for p in prompt if isinstance(p, str)).strip()
    return ""


def _client(api_key: str | None, base_url: str, timeout: float) -> RecallicClient:
    key = api_key or os.environ.get("RECALLIC_API_KEY")
    if not key:
        raise ValueError("pass api_key (a Recallic key), client, or set RECALLIC_API_KEY")
    return RecallicClient(api_key=key, base_url=base_url, timeout=timeout)


def recallic_toolset(api_key: str | None = None, *, base_url: str = "http://localhost:8000",
                     user_id: str | None = None, agent_id: str = "pydantic-ai", mode: str | None = None,
                     limit: int = 5, timeout: float = 30.0, client: RecallicClient | None = None,
                     keep_on_decline: bool = True) -> FunctionToolset[Any]:
    """
    A toolset with `recall_memory(query)` and `save_memory(fact)`. The user comes from the run's deps (a string, or
    `user_id` on the deps), else `user_id`. recall_memory answers "no record" when Recallic finds nothing; when it
    declines but found memories (keep_on_decline), it returns them dated, with a note that Recallic is not sure.
    """
    rc = client or _client(api_key, base_url, timeout)
    toolset: FunctionToolset[Any] = FunctionToolset()

    def _uid(ctx: RunContext[Any]) -> str | None:
        return user_from_deps(ctx.deps) or user_id

    @toolset.tool
    def recall_memory(ctx: RunContext[Any], query: str) -> str:
        """Look up what this user told you in earlier conversations. Use for anything about the user's own life,
        plans or preferences."""
        out = rc.recall(query[:2000], limit=limit, agent_id=agent_id, user_id=_uid(ctx), mode=mode,
                        keep_on_decline=keep_on_decline)
        return format_memories(out, limit, tell_model_on_decline=True)

    @toolset.tool
    def save_memory(ctx: RunContext[Any], fact: str) -> str:
        """Remember a fact the user told you about themselves, in their words (e.g. 'I moved to Pune in March')."""
        res = rc.store(fact[:20000], agent_id=agent_id, user_id=_uid(ctx),
                       metadata={"speaker": "User", "source": "pydantic-ai-tool"})
        status = res.get("status")
        return {"stored": "Saved.", "skipped_duplicate": "Already remembered."}.get(status, f"Not stored ({status}).")

    return toolset


# ---------------------------------------------------------------- capability

@dataclass
class RecallicMemory(AbstractCapability[Any]):
    """
    Automatic long-term memory for a Pydantic AI agent.

    api_key: a Recallic key (default: the RECALLIC_API_KEY environment variable). Role "service" acts for each user
        (give the user per run in the deps); a "user" key acts for itself.
    user_id: the user when the run's deps name none. Per run, the deps are read first: a string is the user id,
        otherwise `deps["user_id"]` or `deps.user_id`.
    agent_id: Recallic agent id; each agent reads back what it wrote (and what any agent shared).
    mode: "cautious" | "cautious_lite" | "balanced" | "helpful" (None: the server's recall.mode).
    store_user_messages: store the user's prompt each run, after recalling (so a question never answers itself).
    tell_model_on_decline: when Recallic finds no memory at all, tell the model not to guess about the user's past.
    keep_on_decline: when Recallic declines but found memories, still give them to the model (dated, with a note that
        Recallic is not sure they answer the message). False: a decline gives the no-record note only.
    tools: also give the model `recall_memory` and `save_memory` tools.
    """

    api_key: str | None = field(default=None, repr=False)
    base_url: str = "http://localhost:8000"
    user_id: str | None = None
    agent_id: str = "pydantic-ai"
    mode: str | None = None
    limit: int = 5
    store_user_messages: bool = True
    tell_model_on_decline: bool = True
    keep_on_decline: bool = True
    tools: bool = False
    timeout: float = 30.0
    client: RecallicClient | None = field(default=None, repr=False)
    id: str | None = field(default="recallic_memory", kw_only=True)

    @cached_property
    def _rc(self) -> RecallicClient:
        return self.client or _client(self.api_key, self.base_url, self.timeout)

    def _user(self, ctx: RunContext[Any]) -> str | None:
        return user_from_deps(ctx.deps) or self.user_id

    def get_toolset(self) -> FunctionToolset[Any] | None:
        if not self.tools:
            return None
        return recallic_toolset(user_id=self.user_id, agent_id=self.agent_id, mode=self.mode, limit=self.limit,
                                client=self._rc, keep_on_decline=self.keep_on_decline)

    def _recall_and_store(self, text: str, user: str | None) -> dict:
        out = self._rc.recall(text[:2000], limit=self.limit, agent_id=self.agent_id, user_id=user, mode=self.mode,
                              keep_on_decline=self.keep_on_decline)
        if self.store_user_messages:  # after recalling: the question must not answer itself
            self._rc.store(text[:20000], agent_id=self.agent_id, user_id=user,
                           metadata={"speaker": "User", "source": "pydantic-ai"})
        return out

    async def before_model_request(self, ctx: RunContext[Any],
                                   request_context: ModelRequestContext) -> ModelRequestContext:
        text = _prompt_text(ctx.prompt)
        if ctx.run_step != 1 or not text:  # once per run, on the user's prompt
            return request_context
        out = await asyncio.to_thread(self._recall_and_store, text, self._user(ctx))
        lines = _lines(out, self.limit)
        if lines:
            ctx.enqueue(RecalledMemoriesPart(content="\n".join(lines), source=UserSource()),
                        placement="before_prompt")
        elif self.tell_model_on_decline:
            ctx.enqueue(NoRecordPart(content=OperatorText(DECLINE_NOTE), source=OperatorSource()))
        return request_context
