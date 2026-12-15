"""
In-process vector index for embedded mode (engine.mode: embedded, or RECALLIC_ENGINE=embedded).

Speaks the same protocol as the C++ engine (/add, /bulk_add, /search, /remove, /drop, /drop_all, /configure,
/namespaces, /status), so the rest of Recallic does not change: internal_client routes calls here instead of over
HTTP. Search is exact (brute-force cosine over one user's vectors), which is what every published benchmark already
used (eval FakeEngine); per-user memory counts are small enough that a matrix product is a few milliseconds.

SQLite stays the source of truth: index_sync.sync() fills this index from episodic_events.embedding at start-up,
exactly as it rebuilds the C++ engine after a restart. Nothing extra is written to disk.
"""
import threading
from contextvars import ContextVar

import numpy as np

INSTANCE = "embedded"


class _Space:
    __slots__ = ("vectors", "matrix", "ids", "dim")

    def __init__(self):
        self.vectors = {}      # id -> unit float32 vector
        self.matrix = None     # cached stack of vectors (rebuilt lazily after a change)
        self.ids = None
        self.dim = 0


class LocalEngine:
    def __init__(self):
        self._spaces = {}
        self._lock = threading.Lock()
        self.params = {"M": 16, "efConstruction": 100, "efSearch": 50}

    # ------------------------------------------------------------------ protocol
    def post(self, path, body=None):
        body = body or {}
        handler = {"/configure": self._configure, "/add": self._add, "/bulk_add": self._bulk_add,
                   "/search": self._search, "/remove": self._remove, "/drop": self._drop,
                   "/drop_all": self._drop_all}.get(path)
        if handler is None:
            raise ValueError(f"unknown engine path {path}")
        return handler(body)

    def get(self, path):
        if path == "/namespaces":
            with self._lock:
                return {ns: {"live": len(s.vectors), "dim": s.dim, "M": self.params["M"],
                             "efConstruction": self.params["efConstruction"]} for ns, s in self._spaces.items()}
        if path in ("/status", "/health"):
            return {"status": "online", "instance": INSTANCE, "mode": "embedded"}
        raise ValueError(f"unknown engine path {path}")

    def ids(self, namespace):
        """The memory ids indexed for one user (backend/embedded.py compares them with SQLite)."""
        with self._lock:
            space = self._spaces.get(namespace)
            return {int(i) for i in space.vectors} if space else set()

    # ------------------------------------------------------------------ handlers
    def _configure(self, body):
        self.params.update({k: body[k] for k in ("M", "efConstruction", "efSearch") if k in body})
        return {"status": "ok"}

    def _put(self, space, item_id, vector):
        v = np.asarray(vector, dtype=np.float32)
        if space.dim and v.shape[0] != space.dim:
            raise ValueError(f"dimension mismatch: index has {space.dim}, vector has {v.shape[0]}")
        n = float(np.linalg.norm(v))
        space.vectors[str(item_id)] = v / n if n else v
        space.dim = v.shape[0]
        space.matrix = None

    def _add(self, body):
        with self._lock:
            self._put(self._spaces.setdefault(body["namespace"], _Space()), body["id"], body["vector"])
        return {"status": "ok", "added": 1}

    def _bulk_add(self, body):
        items = body.get("items") or []
        with self._lock:
            space = self._spaces.setdefault(body["namespace"], _Space())
            for it in items:
                self._put(space, it["id"], it["vector"])
        return {"status": "ok", "added": len(items)}

    def _search(self, body):
        with self._lock:
            space = self._spaces.get(body["namespace"])
            if space is None or not space.vectors:
                return {"results": []}
            if space.matrix is None:
                space.ids = list(space.vectors)
                space.matrix = np.vstack([space.vectors[i] for i in space.ids])
            matrix, ids = space.matrix, space.ids
        q = np.asarray(body["query"], dtype=np.float32)
        if q.shape[0] != matrix.shape[1]:
            raise ValueError(f"dimension mismatch: index has {matrix.shape[1]}, query has {q.shape[0]}")
        n = float(np.linalg.norm(q))
        sims = matrix @ (q / n if n else q)
        k = min(int(body.get("top_k", 10)), len(ids))
        top = np.argpartition(-sims, k - 1)[:k] if k < len(ids) else np.arange(len(ids))
        top = top[np.argsort(-sims[top], kind="stable")]
        return {"results": [{"id": ids[i], "score": float(sims[i])} for i in top]}

    def _remove(self, body):
        with self._lock:
            space = self._spaces.get(body["namespace"])
            removed = space is not None and space.vectors.pop(str(body["id"]), None) is not None
            if removed:
                space.matrix = None
        return {"removed": removed}

    def _drop(self, body):
        with self._lock:
            return {"dropped": self._spaces.pop(body["namespace"], None) is not None}

    def _drop_all(self, body):
        with self._lock:
            n = len(self._spaces)
            self._spaces.clear()
        return {"dropped": n}


# Set while a call works on a data folder that has an index of its own (backend/embedded.py: several folders, one process).
current_engine = ContextVar("recallic_local_engine", default=None)
_engine = None
_engine_lock = threading.Lock()


def engine():
    global _engine
    own = current_engine.get()
    if own is not None:
        return own
    if _engine is None:
        with _engine_lock:
            if _engine is None:
                _engine = LocalEngine()
    return _engine


def reset():
    """Forget every index (tests)."""
    global _engine
    with _engine_lock:
        _engine = None
