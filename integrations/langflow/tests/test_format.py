"""Offline tests (no Recallic server): what the prompt is given for each kind of recall result."""
import asyncio

from langflow_recallic import DECLINE_NOTE, NOT_SURE_NOTE, RecallicRecallComponent, format_memories
from langflow_recallic.components.recallic import recallic_recall
from langflow_recallic.components.recallic.recallic_recall import VALIDITY_NOTE

MEMORY = {"id": 1, "content": "I moved to Pune in March.", "timestamp": 1741000000}  # 3 Mar 2025 UTC


def test_answered_recall_shows_dated_memories_without_the_not_sure_note():
    text = format_memories({"status": "CONSISTENT", "memories": [MEMORY]})
    assert VALIDITY_NOTE in text and "- [03 Mar 2025] I moved to Pune in March." in text
    assert NOT_SURE_NOTE not in text


def test_declined_recall_with_memories_shows_them_and_the_not_sure_note(monkeypatch):
    sent = []

    def fake_post(base_url, api_key, path, body, timeout):
        sent.append(body)
        return {"status": "ABSTAINED", "memories": [MEMORY]}

    monkeypatch.setattr(recallic_recall, "_recallic_post", fake_post)
    comp = RecallicRecallComponent(recallic_url="http://x", api_key="rx_test", recallic_user_id="u",
                                   query="Where do I live?")

    async def both():
        return await comp.recall_message(), await comp.recall_data()

    msg, rows = asyncio.run(both())
    assert "Pune" in msg.text and VALIDITY_NOTE in msg.text and msg.text.endswith(NOT_SURE_NOTE)
    assert DECLINE_NOTE not in msg.text
    assert rows == []  # Memory Data still returns nothing on a decline
    assert sent[-1]["keep_on_decline"] is True


def test_declined_recall_without_memories_gives_the_no_record_note():
    assert format_memories({"status": "NO_MATCH", "memories": []}) == DECLINE_NOTE
    assert format_memories({"status": "ABSTAINED"}) == DECLINE_NOTE
