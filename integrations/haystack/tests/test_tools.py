"""
recallic_tools with Haystack's core Agent (works on Haystack 2.x and 3.x). Against a running Recallic (skipped otherwise;
the recall-text test at the end needs only haystack-ai):
    RECALLIC_URL=http://127.0.0.1:8000 RECALLIC_SERVICE_KEY=rx_... pytest integrations/haystack/tests
"""
import os
import time
import uuid

import pytest

URL, KEY = os.environ.get("RECALLIC_URL"), os.environ.get("RECALLIC_SERVICE_KEY")
live = pytest.mark.skipif(not (URL and KEY), reason="needs a running Recallic (RECALLIC_URL, RECALLIC_SERVICE_KEY)")


@pytest.fixture
def store():
    if not (URL and KEY):
        pytest.skip("needs a running Recallic (RECALLIC_URL, RECALLIC_SERVICE_KEY)")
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


@live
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


@live
def test_a_fixed_user_needs_no_state(store):
    from recallic_haystack import recallic_tools
    user = f"u-{uuid.uuid4().hex[:8]}"
    tools = {t.name: t for t in recallic_tools(store, user_id=user)}
    assert tools["save_memory"].invoke(fact="My sister Riya lives in Delhi.") == "Saved."
    time.sleep(0.2)
    assert "Delhi" in tools["recall_memory"].invoke(query="Where does my sister live?")
    # never said: Recallic declines; with keep_on_decline (default) the near-miss comes back flagged "not sure"
    unsure = tools["recall_memory"].invoke(query="What is my dog's name?")
    assert "No stored memory" in unsure or "Recallic is not sure" in unsure
    strict = {t.name: t for t in recallic_tools(store, user_id=user, keep_on_decline=False)}
    assert "No stored memory" in strict["recall_memory"].invoke(query="What is my dog's name?")


class _FakeMemory:
    def __init__(self, out):
        self.out, self.kwargs = out, None

    def recall(self, query, **kwargs):
        self.kwargs = kwargs
        return self.out


class _FakeStore:
    agent_id, mode = "haystack", None

    def __init__(self, out):
        self.memory = _FakeMemory(out)


def test_recall_text_keeps_declined_memories_with_a_not_sure_note():
    pytest.importorskip("haystack")
    from recallic_haystack import recallic_tools
    from recallic_haystack.tools import HEADER, NO_RECORD, NOT_SURE, VALIDITY

    mems = [{"id": 1, "content": "My sister Riya lives in Delhi.", "timestamp": 1741000000}]
    answered = _FakeStore({"status": "CONSISTENT", "memories": mems})
    text = {t.name: t for t in recallic_tools(answered, user_id="u")}["recall_memory"].invoke(query="Where?")
    assert text.splitlines() == [HEADER, VALIDITY, "- [03 Mar 2025] My sister Riya lives in Delhi."]
    assert answered.memory.kwargs["keep_on_decline"] is True

    declined = _FakeStore({"status": "ABSTAINED", "memories": mems})
    text = {t.name: t for t in recallic_tools(declined, user_id="u")}["recall_memory"].invoke(query="My dog?")
    assert "- [03 Mar 2025] My sister Riya lives in Delhi." in text and text.endswith(NOT_SURE)

    empty = _FakeStore({"status": "ABSTAINED", "memories": []})
    tool = {t.name: t for t in recallic_tools(empty, user_id="u", keep_on_decline=False)}["recall_memory"]
    assert tool.invoke(query="My dog?") == NO_RECORD and empty.memory.kwargs["keep_on_decline"] is False
