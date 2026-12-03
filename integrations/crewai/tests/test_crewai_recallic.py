"""
Live tests against a running Recallic:
    RECALLIC_URL=http://127.0.0.1:8000 RECALLIC_SERVICE_KEY=rx_... pytest tests

The crew tests run a real CrewAI Agent, Task and Crew with a scripted LLM (no network model). The script decides
which tool to call; the test then checks what the tool sent back to the model.
"""
import asyncio
import json
import os
import uuid
from typing import Any, List

os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")

import pytest  # noqa: E402
from crewai import Agent, Crew, Task  # noqa: E402
from crewai.llms.base_llm import BaseLLM  # noqa: E402
from crewai_recallic import (DECLINE_NOTE, NOT_SURE_NOTE, RecallicRecallTool, RecallicSaveTool,  # noqa: E402
                             recallic_tools)

URL, KEY = os.environ.get("RECALLIC_URL"), os.environ.get("RECALLIC_SERVICE_KEY")
pytestmark = pytest.mark.skipif(not (URL and KEY), reason="needs RECALLIC_URL and RECALLIC_SERVICE_KEY")


def _user():
    return f"crew-{uuid.uuid4().hex[:8]}"


def _tools(user, **kw):
    return recallic_tools(KEY, user_id=user, base_url=URL, agent_id="crewai-test", timeout=120, **kw)


class Scripted(BaseLLM):
    """Calls one tool, then gives a final answer. Keeps every prompt it was sent."""
    tool: str = ""
    args: dict = {}
    seen: List[str] = []

    def call(self, messages: Any, tools: Any = None, callbacks: Any = None, available_functions: Any = None,
             from_task: Any = None, from_agent: Any = None, response_model: Any = None) -> str:
        text = messages if isinstance(messages, str) else "\n".join(str(m.get("content", "")) for m in messages)
        self.seen.append(text)
        if len(self.seen) == 1:
            return f"Thought: I should use a tool.\nAction: {self.tool}\nAction Input: {json.dumps(self.args)}"
        return "Thought: I now know the final answer\nFinal Answer: done"


def _crew_run(tools, tool, args):
    llm = Scripted(model="scripted", tool=tool, args=args, seen=[])
    agent = Agent(role="Assistant", goal="Help the user", backstory="You remember what users tell you.",
                  tools=tools, llm=llm, verbose=False, max_iter=3)
    task = Task(description="Handle the user's message.", expected_output="A short reply.", agent=agent)
    Crew(agents=[agent], tasks=[task], verbose=False).kickoff()
    assert len(llm.seen) >= 2, "the tool result never went back to the model"
    return llm.seen[1]  # the prompt that carries the tool's observation


def test_tools_save_recall_and_decline():
    recall, save = _tools(_user())
    assert isinstance(recall, RecallicRecallTool) and isinstance(save, RecallicSaveTool)
    assert save.run(fact="I moved to Pune in March, and my sister Mira is a pediatrician in Goa.") == "Saved."
    assert save.run(fact="I moved to Pune in March, and my sister Mira is a pediatrician in Goa.") \
        == "Already remembered."
    assert "Pune" in recall.run(query="Which city did I move to?")
    never = recall.run(query="What is my brother's name?")
    # a decline that still found memories (keep_on_decline) shows them with the "not sure" note
    assert never == DECLINE_NOTE or never.endswith(NOT_SURE_NOTE)
    assert "don't have a record" in never


def test_users_are_kept_apart():
    a, b = _user(), _user()
    _tools(a)[1].run(fact="My dog is called Bruno.")
    out = _tools(b)[0].run(query="What is my dog called?")
    assert "Bruno" not in out and out == DECLINE_NOTE  # b has no memories at all


def test_async_run():
    recall, save = _tools(_user())

    async def go():
        await save.arun(fact="I work at a bakery in Lisbon.")
        return await recall.arun(query="Where do I work?")

    assert "Lisbon" in asyncio.run(go())


def test_secrets_stay_out_of_serialised_tools():
    recall, _ = _tools(_user())
    dumped = json.dumps(recall.model_dump(mode="json"), default=str)
    assert KEY not in dumped and KEY not in repr(recall)


def test_crew_saves_then_recalls_in_a_later_crew():
    user = _user()
    _crew_run(_tools(user), "save_memory", {"fact": "I moved to Pune in March."})
    seen = _crew_run(_tools(user), "recall_memory", {"query": "Which city did I move to?"})  # a new crew
    assert "Pune" in seen


def test_crew_is_told_there_is_no_record():
    seen = _crew_run(_tools(_user()), "recall_memory", {"query": "What is my brother's name?"})
    assert "don't have a record" in seen
