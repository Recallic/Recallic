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


@pytest.fixture
def local(hermetic, tmp_path, monkeypatch):
    import backend.embedded as embedded
    from backend.api import deps
    from backend.utils import internal_client, local_engine
    monkeypatch.setattr(embedded, "_opened", {})
    deps.reset()
    local_engine.reset()
    monkeypatch.delenv("RECALLIC_INTERNAL_KEY", raising=False)  # no engine secret needed
    # LocalMemory switches the process to embedded mode; record the originals so they are restored afterwards
    monkeypatch.setenv("RECALLIC_ENGINE", "embedded")
    monkeypatch.setenv("RECALLIC_STORAGE_ROOT", str(tmp_path / "data"))
    monkeypatch.setenv("RECALLIC_MODEL_RUNTIME", "torch")  # hermetic models are patched; keep the default runtime
    monkeypatch.setitem(internal_client._state, "instance", None)
    yield embedded.LocalMemory(str(tmp_path / "data"), user_id="alice")
    deps.reset()
    local_engine.reset()


def test_local_memory_runs_without_an_engine(local):
    mem = local
    assert mem.store("I live in Pune.", timestamp=1_700_000_000)["status"] == "stored"
    assert mem.store("I moved to Mumbai.", timestamp=1_700_500_000)["status"] == "stored"
    out = mem.recall("Where do I live?")
    assert out["memories"] and "Mumbai" in out["memories"][0]["content"]
    assert mem.recall("What is my favourite colour?", user_id="bob")["memories"] == []   # other user: nothing
    mid = out["memories"][0]["id"]
    assert mem.delete(mid) is not None
    assert all(m["id"] != mid for m in mem.recall("Where do I live?")["memories"])


def test_update_replaces_the_text_and_keeps_the_time(local):
    mid = local.store("I live in Pune.", timestamp=1_700_000_000)["memory_id"]
    out = local.update(mid, "I live in Nagpur.")
    assert out["status"] == "edited" and out["previous_memory_id"] == mid and out["memory_id"] != mid
    top = local.recall("Where do I live?")["memories"]
    assert [m["content"] for m in top] == ["I live in Nagpur."] and top[0]["timestamp"] == 1_700_000_000
    assert local.update(999_999, "x") is None
    assert local.update(out["memory_id"], "x", user_id="bob") is None  # another user's memory


def test_what_another_process_stores_or_deletes_is_picked_up(local):
    """The other process is the same data folder opened again, with its own vector index."""
    from backend.embedded import _Folder
    old = local.store("I live in Pune.")["memory_id"]
    other = _Folder(local.path)
    with other.writing("alice") as mm:
        new = mm.store("alice", "My sister Asha plays the violin.", agent_id="default_agent")["memory_id"]
        mm.delete("alice", old)
    mine = local._folder
    assert mine.engine.ids("alice") == {old}  # stale until the next call
    local.recall("What does Asha play?")
    assert mine.engine.ids("alice") == {new} == other.engine.ids("alice")
    calls, real = [], mine.mm.episodic.embedding_ids
    mine.mm.episodic.embedding_ids = lambda *a: calls.append(a) or real(*a)
    with mine.active():
        mine.refresh("alice")  # the recall itself may have written; settle first
        calls.clear()
        mine.refresh("alice")
    assert calls == []  # nothing committed since: no id comparison


def test_one_process_can_open_several_folders(local, tmp_path):
    from backend.embedded import LocalMemory
    other = LocalMemory(str(tmp_path / "other"), user_id="alice")  # the same user id on purpose
    a = local.store("I live in Pune.")["memory_id"]
    b = other.store("I live in Mumbai.")["memory_id"]
    assert a == b == 1
    assert [m["content"] for m in local.recall("Where do I live?")["memories"]] == ["I live in Pune."]
    assert [m["content"] for m in other.recall("Where do I live?")["memories"]] == ["I live in Mumbai."]
    assert other.delete(b)["all_copies_gone"] and local.export()["memories"] and not other.export()["memories"]
    assert [m["content"] for m in local.recall("Where do I live?")["memories"]] == ["I live in Pune."]
    assert LocalMemory(local.path)._folder is local._folder


def test_warm_up_says_when_a_model_is_missing_and_retries(local, monkeypatch):
    from backend.brain.features.answer_check import AnswerChecker
    monkeypatch.setattr(AnswerChecker, "_instances", {"earlier failure": None})
    monkeypatch.setattr(type(local._folder.mm.semantic), "embed", lambda self, text: None)
    assert local.warm_up()["embedder"] is None
    assert "earlier failure" not in AnswerChecker._instances


def test_a_downloaded_model_is_linked_not_copied(tmp_path):
    import os
    from backend.brain.models.onnx_runtime import _link_or_copy
    blob, snapshot = tmp_path / "blob", tmp_path / "model.onnx"
    blob.write_bytes(b"weights")
    snapshot.symlink_to(blob)  # as in the Hugging Face cache
    _link_or_copy(str(snapshot), str(tmp_path / "out"))
    assert os.path.samefile(blob, tmp_path / "out") and not (tmp_path / "out").is_symlink()
