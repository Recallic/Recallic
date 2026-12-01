"""memory.index_key: the text a memory is embedded under."""
from backend.brain.memory import index_key

ALL = {"speaker": True, "dates": True, "facts": True}
OFF = {"speaker": False, "dates": False, "facts": False}


def test_off_is_the_message():
    assert index_key.build("I adopted a puppy", "Melanie", [{"relation": "pet", "value": "puppy"}], [], OFF) == \
        "I adopted a puppy"


def test_speaker_resolves_first_person():
    key = index_key.build("I adopted a puppy, my sister loves him", "Melanie", [], [], {**OFF, "speaker": True})
    assert key.startswith("Melanie adopted a puppy") and "Melanie's sister" in key


def test_speaker_already_in_the_text_is_not_repeated():
    key = index_key.build("[8 May 2023] Melanie: I adopted a puppy", "Melanie", [], [], {**OFF, "speaker": True})
    assert key == "[8 May 2023] Melanie: Melanie adopted a puppy"
    assert index_key.build("I adopted a puppy", "Melanie", [], [], {**OFF, "speaker": True}).startswith("Melanie")


def test_the_askers_own_i_is_kept():
    for who in ("User", "human", "me", None):
        assert index_key.build("I adopted a puppy", who, [], [], {**OFF, "speaker": True}) == "I adopted a puppy"


def test_facts_are_appended_once():
    slots = [{"relation": "sister_mira", "value": "a pediatrician in Goa"}] * 2 + [{"relation": "x", "value": ""}]
    key = index_key.build("My sister Mira is a pediatrician in Goa", None, slots, [], {**OFF, "facts": True})
    assert key == "My sister Mira is a pediatrician in Goa\nsister mira: a pediatrician in Goa"


def test_stored_text_is_unchanged(monkeypatch):
    from backend import settings
    real = settings.get
    monkeypatch.setattr(settings, "get", lambda p, d=None: ALL if p == "memory.index_key" else real(p, d))
    from backend.tools.sandbox import Sandbox
    with Sandbox(embedder="hash") as box:
        with box.silenced():
            out = box.mm.store("u", "I adopted a puppy", client_metadata={"speaker": "Melanie"}, timestamp=1.7e9)
        row = box.mm.episodic.get_many("u", [out["memory_id"]])[out["memory_id"]]
        assert row["content"] == "I adopted a puppy"
        assert any("expanded key" in step["detail"] for step in out["processing_log"])
