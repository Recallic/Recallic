"""
recallic_tools with Haystack's core Agent (works on Haystack 2.x and 3.x). Against a running Recallic (skipped otherwise):
    RECALLIC_URL=http://127.0.0.1:8000 RECALLIC_SERVICE_KEY=rx_... pytest integrations/haystack/tests
"""
import os
import time
import uuid

import pytest

URL, KEY = os.environ.get("RECALLIC_URL"), os.environ.get("RECALLIC_SERVICE_KEY")
pytestmark = pytest.mark.skipif(not (URL and KEY), reason="needs a running Recallic (RECALLIC_URL, RECALLIC_SERVICE_KEY)")


@pytest.fixture
def store():
    from haystack.utils import Secret
    from recallic_haystack import RecallicMemoryStore
    return RecallicMemoryStore(api_key=Secret.from_env_var("RECALLIC_SERVICE_KEY"), base_url=URL)


def scripted(calls):
    """A chat generator that first calls the given tools, then answers with the last tool result it saw."""
    from haystack import component
    from haystack.dataclasses import ChatMessage, ToolCall

    @component
    class Scripted:
        def __init__(self):
            self.turn = 0

        @component.output_types(replies=list[ChatMessage])
        def run(self, messages: list[ChatMessage], tools=None, **kwargs):
            self.turn += 1
            if self.turn <= len(calls):
                name, args = calls[self.turn - 1]
                return {"replies": [ChatMessage.from_assistant(tool_calls=[ToolCall(tool_name=name, arguments=args)])]}
            results = [m.tool_call_result.result for m in messages if m.tool_call_result is not None]
            return {"replies": [ChatMessage.from_assistant(results[-1] if results else "")]}
    return Scripted()


def test_the_agent_saves_and_recalls_per_user(store):
    from haystack.components.agents import Agent
    from haystack.dataclasses import ChatMessage
    from recallic_haystack import recallic_tools

    alice, bob = f"a-{uuid.uuid4().hex[:8]}", f"b-{uuid.uuid4().hex[:8]}"
    tools = recallic_tools(store)
    saver = Agent(chat_generator=scripted([("save_memory", {"fact": "I moved to Pune in March for my new job."})]),
                  tools=tools, state_schema={"user_id": {"type": str}})
    saver.warm_up()
    saver.run(messages=[ChatMessage.from_user("I moved to Pune in March for my new job.")], user_id=alice)

    asker = Agent(chat_generator=scripted([("recall_memory", {"query": "Where did the user move?"})]),
                  tools=tools, state_schema={"user_id": {"type": str}})
    asker.warm_up()
    out = asker.run(messages=[ChatMessage.from_user("Where did I move?")], user_id=alice)
    assert "Pune" in out["last_message"].text

    asker2 = Agent(chat_generator=scripted([("recall_memory", {"query": "Where did the user move?"})]),
                   tools=tools, state_schema={"user_id": {"type": str}})
    asker2.warm_up()
    other = asker2.run(messages=[ChatMessage.from_user("Where did I move?")], user_id=bob)
    assert "No stored memory" in other["last_message"].text  # bob never said it: no record, no near-miss


def test_a_fixed_user_needs_no_state(store):
    from recallic_haystack import recallic_tools
    user = f"u-{uuid.uuid4().hex[:8]}"
    tools = {t.name: t for t in recallic_tools(store, user_id=user)}
    assert tools["save_memory"].invoke(fact="My sister Riya lives in Delhi.") == "Saved."
    time.sleep(0.2)
    assert "Delhi" in tools["recall_memory"].invoke(query="Where does my sister live?")
    assert "No stored memory" in tools["recall_memory"].invoke(query="What is my dog's name?")
