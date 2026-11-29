"""
Integrations store their user's messages with metadata {"speaker": "User"}. That user asks in the first person, so
their "I" must stay "I" for the reader (it used to become "User", and "Which city do I live in now?" was declined).
A named speaker's "I" is still rewritten to the name. (The unit suite runs without the reader; measured end to end
in eval/results/speaker_user.)
"""
from backend.brain.memory.recall_engine import reader_speaker


def test_reader_speaker_keeps_names_and_drops_the_asker():
    meta = lambda sp: {"metadata": {"client": {"speaker": sp}}}
    assert reader_speaker(meta("User")) is None and reader_speaker(meta(" human ")) is None
    assert reader_speaker(meta("Caroline")) == "Caroline" and reader_speaker(meta("Assistant")) == "Assistant"
    assert reader_speaker({"metadata": {}}) is None


def test_the_reader_sees_the_users_own_i():
    from backend.brain.features.query import resolve_first_person
    user = {"content": "I moved to Pune.", "metadata": {"client": {"speaker": "User"}}}
    named = {"content": "I moved to Pune.", "metadata": {"client": {"speaker": "Caroline"}}}
    assert resolve_first_person(user["content"], reader_speaker(user)) == "I moved to Pune."
    assert resolve_first_person(named["content"], reader_speaker(named)) == "Caroline moved to Pune."
