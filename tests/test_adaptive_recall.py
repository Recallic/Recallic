"""recall.adaptive: retry a recall with more effort only when it declined or answered with low trust."""
import sqlite3

import pytest

from backend import settings
from backend.brain.memory.recall_engine import RecallEngine

T0 = 1_700_000_000.0
CFG = {"enabled": True, "limit": 20, "deep": True, "on_decline": True, "trust_below": 0.5}


def _result(status, trust=None, latency=100.0, checked=True, log=None, name=""):
    """A minimal _recall result; its deferred writes append `name` to `log`."""
    return {"status": status, "latency_ms": latency,
            "memories": [{"id": 1, "trust": trust}] if status == "CONSISTENT" else [],
            "debug": {"answer_check": {"model": "m"} if checked else None},
            "_record": [lambda: log.append(name)] if log is not None else []}


class FakeEngine:
    """Only what _adaptive_recall uses: _recall, answering from a script, recording the calls."""
    _adaptive_recall = RecallEngine._adaptive_recall
    _rerank_first_pass = staticmethod(lambda: False)
    _escalation_reason = staticmethod(RecallEngine._escalation_reason)

    def __init__(self, *results):
        self.results, self.calls = list(results), []

    def _recall(self, user_id, query, agent_id, top_k, return_candidates, deep, keep_on_decline, record=True,
                rerank_first=False):
        assert record is False  # an adaptive recall defers every write
        self.calls.append({"top_k": top_k, "deep": deep, **({"rerank_first": True} if rerank_first else {})})
        return self.results.pop(0)


def test_escalation_reasons():
    reason = RecallEngine._escalation_reason
    assert reason(_result("ABSTAINED"), CFG) == "declined"
    assert reason(_result("ABSTAINED", checked=False), CFG) is None     # unknown person / no reader: rereading can't help
    assert reason(_result("NO_MATCH", checked=False), CFG) is None
    assert reason(_result("ABSTAINED"), {**CFG, "on_decline": False}) is None
    assert reason(_result("CONSISTENT", trust=0.3), CFG) == "low_trust"
    assert reason(_result("CONSISTENT", trust=0.8), CFG) is None
    assert reason(_result("CONSISTENT", trust=None), CFG) is None       # no trust model: never retried on trust
    assert reason(_result("CONSISTENT", trust=0.3), {**CFG, "trust_below": None}) is None


def test_confident_answer_is_not_retried():
    log = []
    eng = FakeEngine(_result("CONSISTENT", trust=0.9, log=log, name="first"))
    out = eng._adaptive_recall("u", "q", "a", 5, False, None, CFG)
    assert out["adaptive"] == {"escalated": False} and len(eng.calls) == 1
    assert log == ["first"] and "_record" not in out


def test_decline_retried_and_answered_uses_the_retry():
    log = []
    eng = FakeEngine(_result("ABSTAINED", latency=100, log=log, name="first"),
                     _result("CONSISTENT", trust=0.7, latency=500, log=log, name="retry"))
    out = eng._adaptive_recall("u", "q", "a", 5, False, None, CFG)
    assert eng.calls == [{"top_k": 5, "deep": None}, {"top_k": 20, "deep": True}]
    assert out["status"] == "CONSISTENT" and out["latency_ms"] == 600.0
    assert out["adaptive"] == {"escalated": True, "reason": "declined", "first_status": "ABSTAINED",
                               "first_latency_ms": 100, "used": "retry"}
    assert log == ["retry"]  # only the returned recall is logged and reinforces


def test_decline_still_declined_returns_the_first_recall():
    log = []
    eng = FakeEngine(_result("ABSTAINED", latency=100, log=log, name="first"),
                     _result("ABSTAINED", latency=500, log=log, name="retry"))
    out = eng._adaptive_recall("u", "q", "a", 5, False, None, CFG)
    assert out["adaptive"]["used"] == "first" and out["latency_ms"] == 600.0
    assert log == ["first"]


def test_low_trust_answer_gets_the_deeper_recall():
    log = []
    eng = FakeEngine(_result("CONSISTENT", trust=0.2, log=log, name="first"),
                     _result("CONSISTENT", trust=0.6, log=log, name="retry"))
    out = eng._adaptive_recall("u", "q", "a", 5, False, None, CFG)
    assert out["adaptive"]["reason"] == "low_trust" and out["adaptive"]["used"] == "retry"
    assert log == ["retry"]


def test_low_trust_retry_that_declines_keeps_the_first_answer():
    log = []
    eng = FakeEngine(_result("CONSISTENT", trust=0.2, log=log, name="first"),
                     _result("ABSTAINED", log=log, name="retry"))
    out = eng._adaptive_recall("u", "q", "a", 5, False, None, CFG)
    assert out["status"] == "CONSISTENT" and out["adaptive"]["used"] == "first"
    assert log == ["first"]


def test_rerank_first_retry_reads_the_same_number():
    eng = FakeEngine(_result("ABSTAINED"), _result("CONSISTENT", trust=0.9))
    out = eng._adaptive_recall("u", "q", "a", 10, False, None, {**CFG, "limit": 10, "deep": False, "rerank_first": True})
    assert eng.calls[1] == {"top_k": 10, "deep": None, "rerank_first": True} and out["adaptive"]["used"] == "retry"


def test_no_retry_when_it_would_add_nothing():
    eng = FakeEngine(_result("ABSTAINED"))
    out = eng._adaptive_recall("u", "q", "a", 20, False, None, {**CFG, "limit": 10, "deep": False})
    assert out["adaptive"] == {"escalated": False} and len(eng.calls) == 1


# ---------------------------------------------------------------- with a real engine

@pytest.fixture
def override(monkeypatch):
    real = settings.get

    def use(values):
        monkeypatch.setattr(settings, "get", lambda path, default=None: values[path] if path in values else real(path, default))
    return use


def _box():
    from backend.tools.sandbox import Sandbox
    return Sandbox(embedder="hash")


def _reinforcement(db_path):
    with sqlite3.connect(db_path) as c:
        return sorted(c.execute("SELECT id, retrieval_count FROM episodic_events").fetchall())


def test_deferred_record_writes_nothing_until_run():
    with _box() as box:
        with box.silenced():
            box.mm.store("u", "I moved to Pune in March.", timestamp=T0)
        before = _reinforcement(box.mm.episodic.db_path)
        out = box.mm.recall_engine._recall("u", "Where did I move?", "default_agent", 5, record=False)
        assert _reinforcement(box.mm.episodic.db_path) == before
        assert box.mm.recall_engine.recall_log.query_of(out["recall_id"], "u") is None
        for op in out.pop("_record"):
            op()
        assert box.mm.recall_engine.recall_log.query_of(out["recall_id"], "u") is not None


def test_adaptive_recall_end_to_end(override):
    override({"recall.adaptive": {"enabled": True, "limit": 20, "deep": False, "on_decline": True, "trust_below": None}})
    with _box() as box:
        with box.silenced():
            box.mm.store("u", "I moved to Pune in March.", timestamp=T0)
        out = box.mm.retrieve("u", "Where did I move?", limit=5)
        assert "adaptive" in out and "_record" not in out
        assert box.mm.recall_engine.recall_log.query_of(out["recall_id"], "u") is not None
        plain = box.mm.retrieve("u", "Where did I move?", limit=5, adaptive=False)
        assert "adaptive" not in plain
        chosen = box.mm.retrieve("u", "Where did I move?", limit=5, deep=False)   # the caller chose the effort
        assert "adaptive" not in chosen
