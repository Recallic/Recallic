"""
Live tests against a running Recallic:
    RECALLIC_URL=http://127.0.0.1:8000 RECALLIC_SERVICE_KEY=rx_... pytest tests

They run a real Agent Framework `Agent` with a scripted chat client that records what it was sent, so they check
exactly what the model sees. No LLM and no network calls besides Recallic.
"""
import asyncio
import json
import os
import uuid
from typing import Any

import pytest
from agent_framework import Agent, BaseChatClient, ChatResponse, Content, FunctionInvocationLayer, Message
from agent_framework_recallic import NOT_SURE_NOTE, RecallicContextProvider

URL, KEY = os.environ.get("RECALLIC_URL"), os.environ.get("RECALLIC_SERVICE_KEY")
pytestmark = pytest.mark.skipif(not (URL and KEY), reason="needs RECALLIC_URL and RECALLIC_SERVICE_KEY")


class Scripted(FunctionInvocationLayer, BaseChatClient):
    """Replies with the scripted turns in order ("ok" when they run out) and keeps the instructions of every call."""

    def __init__(self, script: list | None = None, **kw: Any) -> None:
        super().__init__(**kw)
        self.script, self.seen, self.tool_results = list(script or []), [], []

    async def _get(self, messages, options):
        self.seen.append(str(options.get("instructions") or ""))
        self.tool_results += [c.result for m in messages for c in m.contents if c.type == "function_result"]
        step = self.script.pop(0) if self.script else "ok"
        if isinstance(step, tuple):  # (tool name, arguments): ask for a tool call
            content = Content.from_function_call(call_id=uuid.uuid4().hex[:8], name=step[0],
                                                 arguments=json.dumps(step[1]))
            return ChatResponse(messages=[Message(role="assistant", contents=[content])])
        return ChatResponse(messages=[Message(role="assistant", contents=[step])])

    def _inner_get_response(self, *, messages, stream, options, **kwargs):
        assert not stream
        return self._get(messages, options)


def _user():
    return f"maf-{uuid.uuid4().hex[:8]}"


def _agent(client, **kw):
    memory = RecallicContextProvider(KEY, base_url=URL, agent_id="maf-test", timeout=120, **kw)
    return Agent(client=client, instructions="You are a helpful assistant.", context_providers=[memory])


async def _say(agent, user, text):
    session = agent.create_session()  # a new session each time: nothing of earlier runs in its history
    session.state["user_id"] = user
    return await agent.run(text, session=session)


def test_recalls_across_sessions_and_declines_honestly():
    user, client = _user(), Scripted()
    agent = _agent(client)

    async def run():
        await _say(agent, user, "I moved to Pune in March, and my sister Mira is a pediatrician in Goa.")
        await _say(agent, user, "Which city did I move to?")
        await _say(agent, user, "What is my brother's name?")

    asyncio.run(run())
    first, found, never = client.seen
    assert first.startswith("You are a helpful assistant.")  # the agent's own instructions are kept
    assert found.startswith("You are a helpful assistant.") and "Pune" in found
    assert "don't have a record" in never
    # a decline that still found memories (keep_on_decline) shows them with the "not sure" note
    assert "Pune" not in never or NOT_SURE_NOTE in never


def test_users_are_kept_apart_and_a_question_does_not_answer_itself():
    a, b, client = _user(), _user(), Scripted()
    agent = _agent(client)

    async def run():
        await _say(agent, a, "My dog is called Bruno.")
        await _say(agent, b, "What is my dog called?")      # b never said it; a's memory must not leak
        await _say(agent, b, "What is my dog called?")      # b's own stored question is not an answer either

    asyncio.run(run())
    assert "Bruno" not in client.seen[1] and "don't have a record" in client.seen[1]
    assert "don't have a record" in client.seen[2]


def test_user_from_run_options_and_constructor():
    user, client = _user(), Scripted()
    agent = _agent(client)

    async def run():
        await agent.run("I'm allergic to peanuts.", options={"user": user})
        await agent.run("What am I allergic to?", options={"user": user})
        fixed = _agent(client, user_id=user)
        await fixed.run("What am I allergic to?")

    asyncio.run(run())
    assert "peanuts" in client.seen[1] and "peanuts" in client.seen[2]


def test_tools_run_in_the_agent_loop_for_the_sessions_user():
    user = _user()
    client = Scripted([("save_memory", {"fact": "My sister's name is Priya."}), "Noted.",
                       ("recall_memory", {"query": "What is my sister's name?"}), "Priya."])
    agent = _agent(client, add_tools=True, store_user_messages=False)

    async def run():
        await _say(agent, user, "Remember my sister is Priya.")
        await _say(agent, user, "Who is my sister?")

    asyncio.run(run())
    assert client.tool_results[0] == "Saved."
    assert "Priya" in client.tool_results[1]
    other = RecallicContextProvider(KEY, base_url=URL, agent_id="maf-test", timeout=120).tools(_user())
    assert "don't have a record" in other[0].func(query="What is my sister's name?")
