"""Offline tests (no Recallic server): what the model is given for each kind of recall result."""
import os

os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")

from pydantic_ai import Agent  # noqa: E402
from pydantic_ai.models.test import TestModel  # noqa: E402
from recallic_pydantic_ai import DECLINE_NOTE, NOT_SURE_NOTE, format_memories, recallic_toolset  # noqa: E402
from recallic_pydantic_ai._memory import VALIDITY_NOTE  # noqa: E402

MEMORY = {"id": 1, "content": "I moved to Pune in March.", "timestamp": 1741000000}  # 3 Mar 2025 UTC


class FakeClient:
    def __init__(self, out):
        self.out, self.calls = out, []

    def recall(self, query, **kw):
        self.calls.append(kw)
        return self.out


def test_answered_recall_shows_dated_memories_without_the_not_sure_note():
    text = format_memories({"status": "CONSISTENT", "memories": [MEMORY]})
    assert VALIDITY_NOTE in text and "- [03 Mar 2025] I moved to Pune in March." in text
    assert NOT_SURE_NOTE not in text


def test_declined_recall_with_memories_shows_them_and_the_not_sure_note():
    text = format_memories({"status": "ABSTAINED", "memories": [MEMORY]})
    assert "Pune" in text and VALIDITY_NOTE in text and text.endswith(NOT_SURE_NOTE)
    assert DECLINE_NOTE not in text


def test_declined_recall_without_memories_gives_the_no_record_note():
    assert format_memories({"status": "NO_MATCH", "memories": []}) == DECLINE_NOTE
    assert format_memories({"status": "ABSTAINED", "memories": []}, tell_model_on_decline=False) == ""


def test_recall_tool_asks_to_keep_memories_on_decline():
    fake = FakeClient({"status": "ABSTAINED", "memories": [MEMORY]})
    agent = Agent(TestModel(call_tools=["recall_memory"]), deps_type=str, toolsets=[recallic_toolset(client=fake)])
    out = agent.run_sync("Where do I live?", deps="u")
    assert "Pune" in out.output and "Recallic is not sure" in out.output
    assert fake.calls[-1]["keep_on_decline"] is True
