"""Offline tests (no Recallic server): what the agent is given for each kind of recall result."""
import os

os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")

from crewai_recallic import DECLINE_NOTE, NOT_SURE_NOTE, format_memories, recallic_tools  # noqa: E402
from crewai_recallic.tools import VALIDITY_NOTE  # noqa: E402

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
    fake = FakeClient({"status": "ABSTAINED", "memories": [MEMORY]})
    text = recallic_tools(client=fake, user_id="u")[0].run(query="Where do I live?")
    assert "Pune" in text and VALIDITY_NOTE in text and text.endswith(NOT_SURE_NOTE)
    assert DECLINE_NOTE not in text
    assert fake.calls[-1]["keep_on_decline"] is True
    recallic_tools(client=fake, user_id="u", keep_on_decline=False)[0].run(query="Where do I live?")
    assert fake.calls[-1]["keep_on_decline"] is False


def test_declined_recall_without_memories_gives_the_no_record_note():
    assert format_memories({"status": "NO_MATCH", "memories": []}) == DECLINE_NOTE
    assert format_memories({"status": "ABSTAINED"}) == DECLINE_NOTE
