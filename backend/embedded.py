"""
Recallic in your own process: no server, no Docker, no vector engine (prototype, 3 Dec 2026).

    from backend.embedded import LocalMemory
    mem = LocalMemory("./recallic-data")          # a folder; created on first use
    mem.store("I moved to Pune last month.")
    mem.recall("Where do I live?")                # same result shape as the HTTP API's `data`

Same pipeline as the server (facts, dates, answer check, re-ranking, deletion receipts) with the vector index held in
memory (backend/utils/local_engine.py) and filled from SQLite at start-up. A few processes on one machine can share a
data folder (an agent's CLI and its gateway, say): before each recall and write, what another process stored or
deleted is picked up from SQLite. One process can open several folders; they share the loaded models. For many users or several machines, run the server.
"""
import os
import sqlite3
import threading
from contextlib import contextmanager

_lock = threading.Lock()
_opened = {}


class _Folder:
    """One open data folder: its memory manager and its vector index.

    Other processes may write to the same folder, so before a call the index is brought in step with SQLite. SQLite's
    data_version changes whenever any other connection commits, so a recall with nothing new costs one pragma. When it
    has changed, the user's memory ids are compared with the index and only the difference is applied.
    """

    def __init__(self, root):
        from backend.brain.memory import index_sync
        from backend.brain.memory.manager import MemoryManager
        from backend.utils.local_engine import LocalEngine
        self.root, self.engine = root, LocalEngine()
        self.lock = threading.RLock()  # held by this process's writes, so a refresh never sees one half done
        with self.active():
            self.mm = MemoryManager()
            index_sync.sync(self.mm.episodic, self.mm.semantic, log=lambda *_: None)
        self.conn = sqlite3.connect(self.mm.episodic.db_path, timeout=30, check_same_thread=False)
        self.seen = {}  # user_id -> data_version at the last comparison

    @contextmanager
    def active(self):
        """Within it, storage paths and the vector index are this folder's (the pipeline starts no threads)."""
        from backend.settings import current_root
        from backend.utils.local_engine import current_engine
        root, engine = current_root.set(self.root), current_engine.set(self.engine)
        try:
            yield
        finally:
            current_engine.reset(engine)
            current_root.reset(root)

    @contextmanager
    def reading(self, user_id):
        with self.active():
            if self.lock.acquire(blocking=False):  # else this process is writing; the next call compares again
                try:
                    self.refresh(user_id)
                finally:
                    self.lock.release()
            yield self.mm

    @contextmanager
    def writing(self, user_id):
        with self.active(), self.lock:
            self.refresh(user_id)
            yield self.mm

    def refresh(self, user_id):
        version = self.conn.execute("PRAGMA data_version").fetchone()[0]  # read before the ids: a commit in between
        if self.seen.get(user_id) == version:                             # is found by the next call
            return
        semantic, episodic = self.mm.semantic, self.mm.episodic
        stored, indexed = episodic.embedding_ids(user_id, semantic.model_name), self.engine.ids(user_id)
        for mid in indexed - stored:
            semantic.remove(user_id, mid)
        missing = sorted(stored - indexed)
        for start in range(0, len(missing), 1000):
            vectors = episodic.get_embeddings(missing[start:start + 1000], semantic.model_name)
            semantic.bulk_index(user_id, list(vectors.items()))
        self.seen[user_id] = version


class LocalMemory:
    def __init__(self, path="./recallic-data", user_id="default", agent_id="default_agent"):
        root = os.path.abspath(os.path.expanduser(path))
        os.makedirs(root, exist_ok=True)
        with _lock:
            if not _opened:
                os.environ["RECALLIC_STORAGE_ROOT"] = root  # for code outside a call; calls use their own folder
                os.environ["RECALLIC_ENGINE"] = "embedded"
                os.environ.setdefault("RECALLIC_MODEL_RUNTIME", "auto")  # torch if installed, else ONNX Runtime
                from backend import settings
                settings.reload()
            if root not in _opened:
                _opened[root] = _Folder(root)
            self._folder = _opened[root]
        self.path, self.user_id, self.agent_id = root, user_id, agent_id

    def _uid(self, user_id):
        return user_id or self.user_id

    def store(self, content, user_id=None, agent_id=None, memory_type="private", metadata=None, timestamp=None):
        uid = self._uid(user_id)
        with self._folder.writing(uid) as mm:
            out = mm.store(uid, content, agent_id=agent_id or self.agent_id, memory_type=memory_type,
                                 client_metadata=metadata, timestamp=timestamp)
        return {k: out.get(k) for k in ("status", "memory_id", "importance", "conflicts")}

    def store_many(self, items, user_id=None, agent_id=None, memory_type="private"):
        """items: [{"content", "timestamp"?, "metadata"?}] in time order."""
        rows = [{"content": i["content"], "timestamp": i.get("timestamp"), "metadata": i.get("metadata"),
                 "memory_type": i.get("memory_type")} for i in items]
        uid = self._uid(user_id)
        with self._folder.writing(uid) as mm:
            return mm.store_many(uid, rows, agent_id=agent_id or self.agent_id, memory_type=memory_type)

    def recall(self, query, user_id=None, agent_id=None, limit=10, mode=None, deep=None, keep_on_decline=None):
        uid = self._uid(user_id)
        with self._folder.reading(uid) as mm:
            return mm.retrieve(uid, query, agent_id=agent_id or self.agent_id, limit=limit,
                               mode=mode, deep=deep, keep_on_decline=keep_on_decline)

    def warm_up(self):
        """Loads (on first use: downloads) the embedding model and the answer check now instead of at the first store
        and recall; writes nothing. For MCP clients, whose first tool call would otherwise wait for the download.
        "embedder" is None or "answer_check" False if that model could not be loaded (no network on first use, say);
        calling it again tries again."""
        from backend.brain.features.answer_check import AnswerChecker
        AnswerChecker.retry_failed()
        with self._folder.active():
            semantic = self._folder.mm.semantic
            return {"embedder": semantic.model_name if semantic.embed("warm up") is not None else None,
                    "answer_check": AnswerChecker.from_config() is not None}

    def update(self, memory_id, content, user_id=None, metadata=None, timestamp=None, keep_previous=False,
               reason=None):
        """Replaces a memory's text, keeping its original time (or the given one). The new version gets a new id:
        {"status": "edited" | "unchanged" | "merged", "memory_id", "previous_memory_id", ...}; None if not found.
        keep_previous: keep the old version as withdrawn, with `reason` (see corrections); never used to answer."""
        uid = self._uid(user_id)
        with self._folder.writing(uid) as mm:
            return mm.edit(uid, memory_id, content, metadata=metadata, timestamp=timestamp,
                           keep_previous=keep_previous, reason=reason)

    def corrections(self, memory_id=None, user_id=None, limit=100):
        """Withdrawn statements, latest first; memory_id: only the versions behind that memory."""
        with self._folder.active():
            return self._folder.mm.corrections.history(self._uid(user_id), memory_id, limit)

    def known(self, at, user_id=None, limit=1000):
        """What was on record at `at` (Unix seconds), statements withdrawn since included and marked."""
        with self._folder.active():
            return self._folder.mm.corrections.known(self._uid(user_id), at, limit)

    def delete(self, memory_id, user_id=None):
        uid = self._uid(user_id)
        with self._folder.writing(uid) as mm:
            return mm.delete(uid, memory_id)

    def export(self, user_id=None):
        from backend.tools.portable import export_user
        with self._folder.active():
            return export_user(self._folder.mm, self._uid(user_id))
