"""recall.context_turns, recall.bridge (off by default) and recall.rerank.first (default: chat)."""
import pytest

from backend import settings
from backend.brain.memory.recall_engine import RecallEngine


def _with(monkeypatch, **over):
    real = settings.get
    monkeypatch.setattr(settings, "get", lambda p, d=None: over[p] if p in over else real(p, d))


def test_all_off_by_default():
    assert not (settings.get("recall.context_turns", {}) or {}).get("enabled")
    assert not (settings.get("recall.bridge", {}) or {}).get("enabled")
    assert RecallEngine._rerank_first_pass() == "chat"  # default since 2026-12-01


def test_context_turns_attach_the_messages_around(monkeypatch):
    _with(monkeypatch, **{"recall.context_turns": {"enabled": True, "before": 1, "after": 1, "max_gap_minutes": 60}})
    from backend.tools.sandbox import Sandbox
    with Sandbox(embedder="hash") as box:
        with box.silenced():
            for i, text in enumerate(["Do you have a dog?", "Yes, I adopted one last week.", "Their name is Luna.",
                                      "Lovely!"]):
                box.mm.store("u", text, timestamp=1.7e9 + 60 * i)
        engine = box.mm.recall_engine if hasattr(box.mm, "recall_engine") else None
        rows = box.mm.episodic.list_recent("u", 10)
        luna = next(r for r in rows if r["content"] == "Their name is Luna.")
        mems = [dict(luna)]
        (engine or RecallEngine(box.mm.episodic, box.mm.semantic))._attach_context_turns("u", None, mems)
        assert len(mems[0]["context_before"]) == 1 and mems[0]["context_before"][0].startswith("Yes, I adopted one last week")  # dates resolved
        assert mems[0]["context_after"] == ["Lovely!"]


class _FakeEpisodic:
    def __init__(self, vecs):
        self.vecs = vecs

    def get_embeddings(self, ids, model):
        return {i: self.vecs[i] for i in ids if i in self.vecs}


class _FakeSemantic:
    model_name = "fake"


def _mem(i, text):
    return {"id": i, "content": text, "relevance": 1.0 - i / 100}


def test_bridge_brings_up_a_memory_naming_what_the_top_results_name(monkeypatch):
    np = pytest.importorskip("numpy")
    _with(monkeypatch, **{"recall.bridge": {"enabled": True, "by": "entities", "slots": 1, "seeds": 1, "weight": 0.5,
                                            "pool": 50}})
    e = lambda *v: np.asarray(v, dtype=np.float32)  # noqa: E731
    ranked = [_mem(1, "Melanie: my sister moved to Austin"), _mem(2, "Melanie: work was long"),
              _mem(3, "Melanie: I like tea"), _mem(4, "Melanie: Austin has great tacos"), _mem(5, "Melanie: cats")]
    vecs = {1: e(1, 1, 0), 2: e(0, 0, 1), 3: e(0, 1, 0), 4: e(1, 1, 0.1), 5: e(1, 1, 0)}
    eng = RecallEngine.__new__(RecallEngine)
    eng.episodic, eng.semantic = _FakeEpisodic(vecs), _FakeSemantic()
    out = eng._bridge("Where did Melanie's sister move?", ranked, 3, e(1, 0, 0), ranked)
    assert [m["id"] for m in out[:3]] == [1, 2, 4]  # 5 is closer but names nothing from the top result
    assert out[2]["found_by"] == "bridge" and len(out) == 5


def test_bridge_off_or_nothing_to_bridge_keeps_the_order(monkeypatch):
    np = pytest.importorskip("numpy")
    ranked = [_mem(i, "plain text") for i in range(1, 6)]
    eng = RecallEngine.__new__(RecallEngine)
    eng.episodic, eng.semantic = _FakeEpisodic({i: np.ones(3, dtype=np.float32) for i in range(1, 6)}), _FakeSemantic()
    assert eng._bridge("q", ranked, 3, np.ones(3), ranked) == ranked
    _with(monkeypatch, **{"recall.bridge": {"enabled": True, "by": "entities", "slots": 1, "seeds": 1}})
    assert eng._bridge("q", ranked, 3, np.ones(3), ranked) == ranked


def test_rerank_first_reads_the_config(monkeypatch):
    _with(monkeypatch, **{"recall.rerank": {"first": True}})
    assert RecallEngine._rerank_first_pass()


def test_rerank_first_chat_setting_and_rule(monkeypatch):
    _with(monkeypatch, **{"recall.rerank": {"first": "chat"}})
    assert RecallEngine._rerank_first_pass() == "chat"
    said = lambda who: {"metadata": {"client": {"speaker": who}} if who else {}}  # noqa: E731
    assert RecallEngine._chat_memories([said("Melanie"), said("Caroline"), said("User")])
    assert not RecallEngine._chat_memories([said("User"), said("Assistant"), said("Melanie")])
    assert not RecallEngine._chat_memories([said(None), said(None)])
    assert not RecallEngine._chat_memories([])
