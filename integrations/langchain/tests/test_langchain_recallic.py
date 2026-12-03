"""
Live tests against a running Recallic:
    RECALLIC_URL=http://127.0.0.1:8000 RECALLIC_SERVICE_KEY=rx_... pytest tests

The agent tests run a real LangChain `create_agent` graph (LangGraph underneath) with a scripted chat model that
records what it was sent, so they check exactly what the model sees.
"""
import asyncio
import os
import uuid
from typing import Any, List, Optional

import pytest
from langchain.agents import create_agent
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_recallic import RecallicMiddleware, RecallicRetriever, recallic_tools
from langchain_recallic.memory import NOT_SURE_NOTE

URL, KEY = os.environ.get("RECALLIC_URL"), os.environ.get("RECALLIC_SERVICE_KEY")
pytestmark = pytest.mark.skipif(not (URL and KEY), reason="needs RECALLIC_URL and RECALLIC_SERVICE_KEY")


class Recorder(BaseChatModel):
    """Replies "ok" and keeps the system message of every call."""
    seen: List[str] = []

    @property
    def _llm_type(self) -> str:
        return "recorder"

    def bind_tools(self, tools: Any, **kwargs: Any) -> "Recorder":
        return self

    def _generate(self, messages: List[BaseMessage], stop: Optional[List[str]] = None, run_manager: Any = None,
                  **kw: Any) -> ChatResult:
        self.seen.append("\n".join(str(m.content) for m in messages if m.type == "system"))
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content="ok"))])


def _user():
    return f"lc-{uuid.uuid4().hex[:8]}"


def _agent(model, **kw):
    return create_agent(model, tools=[], system_prompt="You are a helpful assistant.",
                        middleware=[RecallicMiddleware(KEY, base_url=URL, agent_id="lc-test", timeout=120, **kw)])


def _say(agent, user, text):
    return agent.invoke({"messages": [{"role": "user", "content": text}]}, config={"configurable": {"user_id": user}})


def test_middleware_recalls_across_threads_and_declines_honestly():
    user, model = _user(), Recorder(seen=[])
    agent = _agent(model)
    _say(agent, user, "I moved to Pune in March, and my sister Mira is a pediatrician in Goa.")
    _say(agent, user, "Which city did I move to?")        # a new run: nothing of the first one in its messages
    _say(agent, user, "What is my brother's name?")
    first, found, never = model.seen
    assert first.startswith("You are a helpful assistant.")  # the app's own system prompt is kept
    assert "Pune" in found
    assert "don't have a record" in never
    # a decline that still found memories (keep_on_decline) shows them with the "not sure" note
    assert "Pune" not in never or NOT_SURE_NOTE in never


def test_users_are_kept_apart_and_a_question_does_not_answer_itself():
    a, b, model = _user(), _user(), Recorder(seen=[])
    agent = _agent(model)
    _say(agent, a, "My dog is called Bruno.")
    _say(agent, b, "What is my dog called?")               # b never said it; a's memory must not leak
    _say(agent, b, "What is my dog called?")               # b's own stored question is not an answer either
    assert "Bruno" not in model.seen[1] and "don't have a record" in model.seen[1]
    assert "don't have a record" in model.seen[2]


def test_middleware_async_and_fixed_user():
    user, model = _user(), Recorder(seen=[])
    agent = _agent(model, user_id=user)

    async def run():
        await agent.ainvoke({"messages": [{"role": "user", "content": "I'm allergic to peanuts."}]})
        await agent.ainvoke({"messages": [{"role": "user", "content": "What am I allergic to?"}]})

    asyncio.run(run())
    assert "peanuts" in model.seen[1]


def test_retriever_returns_memories_or_nothing():
    user = _user()
    tools = {t.name: t for t in recallic_tools(KEY, base_url=URL, user_id=user, agent_id="lc-test", timeout=120)}
    assert tools["save_memory"].invoke({"fact": "I work at Infosys in Bangalore."}) == "Saved."
    assert tools["save_memory"].invoke({"fact": "I work at Infosys in Bangalore."}) == "Already remembered."
    r = RecallicRetriever(api_key=KEY, base_url=URL, user_id=user, agent_id="lc-test", timeout=120)
    docs = r.invoke("Where do I work?")
    assert docs and "Infosys" in docs[0].page_content and docs[0].metadata["source"] == "recallic"
    assert r.invoke("What is my brother's name?") == []


def test_tools_read_the_user_from_the_run_config():
    user = _user()
    tools = {t.name: t for t in recallic_tools(KEY, base_url=URL, agent_id="lc-test", timeout=120)}
    cfg = {"configurable": {"user_id": user}}
    tools["save_memory"].invoke({"fact": "My sister's name is Priya."}, config=cfg)
    assert "Priya" in tools["recall_memory"].invoke({"query": "What is my sister's name?"}, config=cfg)
    other = {"configurable": {"user_id": _user()}}
    assert "don't have a record" in tools["recall_memory"].invoke({"query": "What is my sister's name?"}, config=other)
