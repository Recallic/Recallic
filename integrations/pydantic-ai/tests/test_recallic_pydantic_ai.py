"""
Live tests against a running Recallic:
    RECALLIC_URL=http://127.0.0.1:8000 RECALLIC_SERVICE_KEY=rx_... pytest tests

They run a real Pydantic AI `Agent` with a scripted `FunctionModel` that records what it was sent, so they check
exactly what the model sees. No LLM and no network calls besides Recallic.
"""
import asyncio
import os
import uuid
from dataclasses import dataclass

import pytest
from pydantic_ai import Agent
from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart, ToolReturnPart
from pydantic_ai.models.function import FunctionModel
from pydantic_ai.models.test import TestModel
from recallic_pydantic_ai import (NOT_SURE_NOTE, NoRecordPart, RecalledMemoriesPart, RecallicMemory,
                                  recallic_toolset)

URL, KEY = os.environ.get("RECALLIC_URL"), os.environ.get("RECALLIC_SERVICE_KEY")
pytestmark = pytest.mark.skipif(not (URL and KEY), reason="needs RECALLIC_URL and RECALLIC_SERVICE_KEY")
os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")


class Recorder:
    """A scripted model: replies with the scripted turns in order ("ok" when they run out), keeps what it was sent."""

    def __init__(self, script=None):
        self.script, self.seen, self.tool_results = list(script or []), [], []

    def __call__(self, messages, info):
        self.seen.append((info.instructions or "") + "\n" + repr(messages))
        self.tool_results += [p.content for m in messages for p in m.parts
                              if isinstance(p, ToolReturnPart) and p.tool_call_id.startswith("t-")]
        step = self.script.pop(0) if self.script else "ok"
        if isinstance(step, tuple):  # (tool name, arguments): ask for a tool call
            return ModelResponse(parts=[ToolCallPart(step[0], step[1], tool_call_id=f"t-{uuid.uuid4().hex[:6]}")])
        return ModelResponse(parts=[TextPart(step)])


def _user():
    return f"pyd-{uuid.uuid4().hex[:8]}"


def _agent(model, deps_type=str, **kw):
    memory = RecallicMemory(KEY, base_url=URL, agent_id="pyd-test", timeout=120, **kw)
    return Agent(model, instructions="You are a helpful assistant.", deps_type=deps_type, capabilities=[memory])


def test_recalls_across_runs_and_declines_honestly():
    user, model = _user(), Recorder()
    agent = _agent(FunctionModel(model))
    agent.run_sync("I moved to Pune in March, and my sister Mira is a pediatrician in Goa.", deps=user)
    found = agent.run_sync("Which city did I move to?", deps=user)        # a new run, no shared history
    never = agent.run_sync("What is my brother's name?", deps=user)
    assert model.seen[0].startswith("You are a helpful assistant.")      # the agent's own instructions are kept
    assert "Pune" in model.seen[1] and "user_memories" in model.seen[1]
    assert "don't have a record" in model.seen[2]
    assert any(isinstance(p, RecalledMemoriesPart) for m in found.all_messages() for p in getattr(m, "parts", []))
    # a decline that still found memories (keep_on_decline) gives them with the "not sure" note, else the no-record note
    never_parts = [p for m in never.all_messages() for p in getattr(m, "parts", [])]
    assert any(isinstance(p, NoRecordPart) for p in never_parts) or any(
        isinstance(p, RecalledMemoriesPart) and p.content.endswith(NOT_SURE_NOTE) for p in never_parts)
    assert "Pune" not in model.seen[2] or "Recallic is not sure" in model.seen[2]


def test_users_are_kept_apart_and_a_question_does_not_answer_itself():
    a, b, model = _user(), _user(), Recorder()
    agent = _agent(FunctionModel(model))
    agent.run_sync("My dog is called Bruno.", deps=a)
    agent.run_sync("What is my dog called?", deps=b)        # b never said it; a's memory must not leak
    agent.run_sync("What is my dog called?", deps=b)        # b's own stored question is not an answer either
    assert "Bruno" not in model.seen[1] and "don't have a record" in model.seen[1]
    assert "don't have a record" in model.seen[2]


def test_user_from_deps_object_async_and_fixed_user():
    @dataclass
    class Deps:
        user_id: str

    user, model = _user(), Recorder()
    agent = _agent(FunctionModel(model), deps_type=Deps)

    async def run():
        first = await agent.run("I'm allergic to peanuts.", deps=Deps(user))
        await agent.run("What am I allergic to?", deps=Deps(user), message_history=first.all_messages())

    asyncio.run(run())
    fixed = _agent(FunctionModel(model), deps_type=type(None), user_id=user)
    fixed.run_sync("What am I allergic to?")
    assert "peanuts" in model.seen[1].split("allergic to peanuts.", 1)[-1]  # recalled, not just the old history
    assert "peanuts" in model.seen[2]


def test_tools_in_the_agent_loop_read_the_user_from_deps():
    user = _user()
    model = Recorder([("save_memory", {"fact": "My sister's name is Priya."}), "Noted.",
                      ("recall_memory", {"query": "What is my sister's name?"}), "Priya."])
    agent = _agent(FunctionModel(model), tools=True, store_user_messages=False)
    agent.run_sync("Remember my sister is Priya.", deps=user)
    agent.run_sync("Who is my sister?", deps=user)
    assert model.tool_results[0] == "Saved."
    assert "Priya" in model.tool_results[1]
    # recall runs once per run, not once per model request in the tool loop
    assert model.seen[1].count("don't have a record") == 1


def test_toolset_with_test_model():
    user = _user()
    tools = recallic_toolset(KEY, base_url=URL, agent_id="pyd-test", timeout=120)
    agent = Agent(TestModel(call_tools=["recall_memory"]), deps_type=str, toolsets=[tools])
    out = agent.run_sync("What is my sister's name?", deps=user)
    assert "don't have a record" in out.output
