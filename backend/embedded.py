"""
Recallic in your own process: no server, no Docker, no vector engine (prototype, 3 Dec 2026).

    from backend.embedded import LocalMemory
    mem = LocalMemory("./recallic-data")          # a folder; created on first use
    mem.store("I moved to Pune last month.")
    mem.recall("Where do I live?")                # same result shape as the HTTP API's `data`

Same pipeline as the server (facts, dates, answer check, re-ranking, deletion receipts) with the vector index held in
memory (backend/utils/local_engine.py) and filled from SQLite at start-up. One process should own a data folder at a
time; for several processes or apps, run the server.
"""
import os
import threading

_lock = threading.Lock()
_opened = {}


class LocalMemory:
    def __init__(self, path="./recallic-data", user_id="default", agent_id="default_agent"):
        root = os.path.abspath(os.path.expanduser(path))
        os.makedirs(root, exist_ok=True)
        with _lock:
            other = next((p for p in _opened if p != root), None)
            if other:
                raise RuntimeError(f"this process already uses {other}; one data folder per process")
            os.environ["RECALLIC_STORAGE_ROOT"] = root
            os.environ["RECALLIC_ENGINE"] = "embedded"
            os.environ.setdefault("RECALLIC_MODEL_RUNTIME", "auto")  # torch if installed, else ONNX Runtime
            if root not in _opened:
                from backend import settings
                settings.reload()
                from backend.api.deps import get_memory_manager
                from backend.brain.memory import index_sync
                mm = get_memory_manager()
                index_sync.sync(mm.episodic, mm.semantic, log=lambda *_: None)
                _opened[root] = mm
            self._mm = _opened[root]
        self.path, self.user_id, self.agent_id = root, user_id, agent_id

    def _uid(self, user_id):
        return user_id or self.user_id

    def store(self, content, user_id=None, agent_id=None, memory_type="private", metadata=None, timestamp=None):
        out = self._mm.store(self._uid(user_id), content, agent_id=agent_id or self.agent_id, memory_type=memory_type,
                             client_metadata=metadata, timestamp=timestamp)
        return {k: out.get(k) for k in ("status", "memory_id", "importance", "conflicts")}

    def store_many(self, items, user_id=None, agent_id=None, memory_type="private"):
        """items: [{"content", "timestamp"?, "metadata"?}] in time order."""
        rows = [{"content": i["content"], "timestamp": i.get("timestamp"), "metadata": i.get("metadata"),
                 "memory_type": i.get("memory_type")} for i in items]
        return self._mm.store_many(self._uid(user_id), rows, agent_id=agent_id or self.agent_id, memory_type=memory_type)

    def recall(self, query, user_id=None, agent_id=None, limit=10, mode=None, deep=None, keep_on_decline=None):
        return self._mm.retrieve(self._uid(user_id), query, agent_id=agent_id or self.agent_id, limit=limit,
                                 mode=mode, deep=deep, keep_on_decline=keep_on_decline)

    def warm_up(self):
        """Loads (on first use: downloads) the embedding model and the answer check now instead of at the first store
        and recall; writes nothing. For MCP clients, whose first tool call would otherwise wait for the download."""
        from backend.brain.features.answer_check import AnswerChecker
        self._mm.semantic.embed("warm up")
        return {"embedder": self._mm.semantic.model_name, "answer_check": AnswerChecker.from_config() is not None}

    def delete(self, memory_id, user_id=None):
        return self._mm.delete(self._uid(user_id), memory_id)

    def export(self, user_id=None):
        from backend.tools.portable import export_user
        return export_user(self._mm, self._uid(user_id))
