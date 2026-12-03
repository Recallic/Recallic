"""Python SDK: context() and answer() (Recallic for an AI, 3 Dec 2026) against a live server, no LLM."""
import sys

from tests.conftest import ROOT
from tests.test_clients import live_server  # noqa: F401 (fixture)


def _sdk():
    sys.path.insert(0, str(ROOT / "sdk" / "python"))
    from recallic import Memory
    from recallic import context as ctx
    from recallic.mcp_server import RecallicMCP
    return Memory, ctx, RecallicMCP


def test_context_and_answer(live_server, api_keys):  # noqa: F811
    Memory, ctx, _ = _sdk()
    mem = Memory(api_key=api_keys["alice"]["X-API-Key"], base_url=live_server)
    mem.store("I live in Kochi, close to Marine Drive", timestamp=1.68e9)
    text = mem.context("Which city do I live in?")
    assert ctx.VALIDITY in text and "Kochi" in text and text.splitlines()[0] == ctx.HEADER

    seen = {}

    def llm(system, user):
        seen["user"] = user
        return "I don't know."
    res = mem.answer("Which city do I live in?", llm)
    assert ctx.VALIDITY in seen["user"] and "Kochi" in seen["user"]
    assert res["llm_answer"] == "I don't know."
    if res["recall"]["status"] == "CONSISTENT" and (res["recall"]["answer"] or {}).get("margin", -1) >= 0:
        assert res == {**res, "answer": res["recall"]["answer"]["text"], "source": "recallic"}

    res = mem.answer("Which city do I live in?", lambda s, u: "Kochi")
    assert res["answer"] == "Kochi" and res["source"] == "llm"


def test_context_without_memories_and_combine():
    _, ctx, _ = _sdk()
    assert ctx.format_context({"status": "NO_MATCH", "memories": []}) == ctx.NO_RECORD
    unsure = ctx.format_context({"status": "ABSTAINED", "memories": [{"content": "I go to F45", "timestamp": 1.7e9}]})
    assert unsure.endswith(ctx.UNSURE_NOTE) and "I go to F45" in unsure
    assert ctx.combine("I don't know", {"status": "ABSTAINED", "answer": None}) == {"answer": None, "source": "none"}
    assert ctx.combine("I don't know", {"status": "CONSISTENT", "answer": {"text": "Pune", "margin": -0.5}})["source"] == "none"
    assert ctx.combine("i do not know", {"status": "CONSISTENT", "answer": {"text": "Pune", "margin": 0.5}})["answer"] == "Pune"


def test_answer_skips_llm_without_memories():
    _, ctx, _ = _sdk()

    class Empty:
        def recall(self, q, **kw):
            assert kw["keep_on_decline"] is True
            return {"status": "NO_MATCH", "memories": []}
    called = []
    res = ctx.answer(Empty(), "Who is my dentist?", lambda s, u: called.append(1) or "x")
    assert res["source"] == "none" and not called


def test_mcp_recall_shows_unsure_memories():
    _, ctx, RecallicMCP = _sdk()

    class Fake:
        def recall(self, q, **kw):
            assert kw["keep_on_decline"] is True
            return {"status": "ABSTAINED", "recall_id": "r1", "receipt": {"reason": "no answer found"},
                    "memories": [{"id": 7, "content": "I go to F45", "timestamp": 1.7e9, "relevance": 0.4}]}
    out = RecallicMCP(Fake())._recall("Which gym do I go to?")
    assert "I go to F45" in out and ctx.VALIDITY in out and out.endswith(ctx.UNSURE_NOTE)
