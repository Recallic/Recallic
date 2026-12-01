"""Mode cautious_lite: cautious (its reader, verifier setting, update classifier) plus the re-rank retry on decline.
Plain cautious is unchanged."""
from backend import settings
from backend.brain.features import modes, answer_check, answer_verify
from backend.brain.memory import update_classifier
from backend.brain.memory.recall_engine import RecallEngine


def _in(mode, fn):
    token = modes.use(mode)
    try:
        return fn()
    finally:
        modes.reset(token)


def test_mode_is_known_and_reads_like_cautious():
    assert modes.resolve("cautious_lite") == "cautious_lite"
    for m in ("cautious", "cautious_lite"):
        assert _in(m, modes.cautious)
        assert _in(m, lambda: answer_check._cfg()["model"]) == settings.get("recall.answer_check")["cautious"]["model"]
        assert _in(m, update_classifier.active)
        assert _in(m, lambda: answer_verify.config()["enabled"]) == _in("cautious", lambda: answer_verify.config()["enabled"])
    for m in ("balanced", "helpful"):
        assert not _in(m, modes.cautious)


def test_profile_is_the_rerank_retry():
    cfg = RecallEngine.adaptive_config("cautious_lite")
    assert cfg["enabled"] and cfg["rerank_first"] and cfg["on_decline"] and not cfg["deep"]
    assert cfg["limit"] == 10 and cfg["trust_below"] is None
    assert not RecallEngine.adaptive_config()["enabled"]  # the general switch stays off


class _Engine:
    multi_stage_recall = RecallEngine.multi_stage_recall
    adaptive_config = staticmethod(RecallEngine.adaptive_config)
    _rerank_first_pass = staticmethod(lambda: False)

    def __init__(self):
        self.calls = []

    def _recall(self, *a, **k):
        self.calls.append(("plain", modes.current()))
        return {"status": "CONSISTENT"}

    def _adaptive_recall(self, user_id, query, agent_id, top_k, rc, keep, cfg):
        self.calls.append(("adaptive", modes.current(), cfg["rerank_first"]))
        return {"status": "CONSISTENT"}


def test_only_cautious_lite_retries():
    eng = _Engine()
    eng.multi_stage_recall("u", "q", mode="cautious_lite")
    eng.multi_stage_recall("u", "q", mode="cautious")
    eng.multi_stage_recall("u", "q", mode="cautious_lite", adaptive=False)  # a caller can still turn it off
    assert eng.calls == [("adaptive", "cautious_lite", True), ("plain", "cautious"), ("plain", "cautious_lite")]


def test_public_api_accepts_it():
    from backend.api.public.public_api import RecallRequest
    assert RecallRequest(query="q", mode="cautious_lite").mode == "cautious_lite"
