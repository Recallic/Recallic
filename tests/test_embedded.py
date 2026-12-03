"""Embedded mode: the in-process vector index gives the same results as the brute-force engine every benchmark used,
and LocalMemory stores, recalls, updates, declines and deletes without an engine process."""
import numpy as np
import pytest

from backend.utils.local_engine import LocalEngine
from eval.run_eval import FakeEngine


def test_local_engine_matches_the_benchmark_engine():
    rng = np.random.default_rng(7)
    local, fake = LocalEngine(), FakeEngine()
    for ns in ("alice", "bob"):
        items = [{"id": str(i), "vector": rng.normal(size=384).tolist()} for i in range(500)]
        for eng in (local, fake):
            eng.post("/bulk_add", {"namespace": ns, "items": items})
    for eng in (local, fake):
        eng.post("/remove", {"namespace": "alice", "id": "17"})
    for _ in range(20):
        q = rng.normal(size=384).tolist()
        for ns in ("alice", "bob"):
            a = local.post("/search", {"namespace": ns, "query": q, "top_k": 50})["results"]
            b = fake.post("/search", {"namespace": ns, "query": q, "top_k": 50})["results"]
            assert [r["id"] for r in a] == [r["id"] for r in b]
            assert np.allclose([r["score"] for r in a], [r["score"] for r in b], atol=1e-5)
    assert local.get("/namespaces")["alice"]["live"] == 499
    assert local.post("/search", {"namespace": "nobody", "query": [1.0] * 384})["results"] == []
    with pytest.raises(ValueError, match="dimension mismatch"):
        local.post("/add", {"namespace": "bob", "id": "x", "vector": [1.0, 2.0]})


def test_local_memory_runs_without_an_engine(hermetic, tmp_path, monkeypatch):
    import backend.embedded as embedded
    from backend.api import deps
    from backend.utils import local_engine
    monkeypatch.setattr(embedded, "_opened", {})
    deps.reset()
    local_engine.reset()
    monkeypatch.delenv("RECALLIC_INTERNAL_KEY", raising=False)  # no engine secret needed
    # LocalMemory switches the process to embedded mode; record the originals so they are restored afterwards
    monkeypatch.setenv("RECALLIC_ENGINE", "embedded")
    monkeypatch.setenv("RECALLIC_STORAGE_ROOT", str(tmp_path / "data"))
    monkeypatch.setenv("RECALLIC_MODEL_RUNTIME", "torch")  # hermetic models are patched; keep the default runtime
    from backend.utils import internal_client
    monkeypatch.setitem(internal_client._state, "instance", None)
    mem = embedded.LocalMemory(str(tmp_path / "data"), user_id="alice")
    assert mem.store("I live in Pune.", timestamp=1_700_000_000)["status"] == "stored"
    assert mem.store("I moved to Mumbai.", timestamp=1_700_500_000)["status"] == "stored"
    out = mem.recall("Where do I live?")
    assert out["memories"] and "Mumbai" in out["memories"][0]["content"]
    assert mem.recall("What is my favourite colour?", user_id="bob")["memories"] == []   # other user: nothing
    mid = out["memories"][0]["id"]
    assert mem.delete(mid) is not None
    assert all(m["id"] != mid for m in mem.recall("Where do I live?")["memories"])
    deps.reset()
    local_engine.reset()
