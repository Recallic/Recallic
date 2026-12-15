"""Recallic inside Hermes: the engine (``recallic[local]``) on a folder of this machine, with no server and no key.

``LocalClient`` has the four calls of ``recallic.Memory`` the provider uses. The engine and its two models load on a
background thread, so Hermes starts at once; until they are ready each call raises ``NotReady`` and turns go ahead
without memory. Messages not stored by exit are kept in ``<folder>/pending`` and stored at the next start.
"""

from __future__ import annotations

import json
import logging
import os
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

DOWNLOAD_MB = 630  # bge-small-en-v1.5 (130) and roberta-base-squad2 (500), from the Hugging Face Hub, first use only
_MODELS = 2
_RETRY_SECS = (10, 30, 60, 300)  # between failed loads (no network for the first download, say); the last repeats


class NotReady(RuntimeError):
    """The engine is still loading. Not a failure: the circuit breaker does not count it."""


class NotFound(LookupError):
    """No such memory for this user; ``status`` as in the HTTP client's errors."""
    status = 404


_clients: Dict[str, "LocalClient"] = {}
_clients_lock = threading.Lock()


def open_client(path: str, models_dir: str) -> "LocalClient":
    """The client of a folder, loading in the background. Sessions of one process share it."""
    with _clients_lock:
        client = _clients.get(path)
        if client is None:
            client = _clients[path] = LocalClient(path, models_dir)
        client.start()
        return client


def load_engine(path: str, models_dir: str, progress: bool = False) -> Any:
    """Opens the folder and loads both models (downloading them on first use); raises unless both work. Without the
    answer check the engine would still answer, but wrongly far more often, so that does not count as loaded."""
    os.makedirs(path, mode=0o700, exist_ok=True)
    os.environ.setdefault("RECALLIC_ONNX_DIR", models_dir)
    from huggingface_hub.utils import are_progress_bars_disabled, disable_progress_bars, enable_progress_bars
    quiet = not progress and not are_progress_bars_disabled()
    if quiet:  # a progress bar would draw over Hermes's screen
        disable_progress_bars()
    try:
        from recallic import LocalMemory
        memory = LocalMemory(path)
        loaded = memory.warm_up()
    finally:
        if quiet:
            enable_progress_bars()
    if not (loaded.get("embedder") and loaded.get("answer_check")):
        raise RuntimeError(f"could not load Recallic's models (they are downloaded once, about {DOWNLOAD_MB} MB, from "
                           "huggingface.co)")
    return memory


class LocalClient:
    def __init__(self, path: str, models_dir: str):
        self.path, self.models_dir = path, models_dir
        self._memory: Any = None
        self._ready = threading.Event()
        self._error = ""
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()

    # -- loading -------------------------------------------------------------

    def start(self) -> None:
        with self._lock:
            if self._ready.is_set() or (self._thread is not None and self._thread.is_alive()):
                return
            # A plain thread on purpose: it serves every session, so it must not carry one session's context.
            self._thread = threading.Thread(target=self._load, name="recallic-load", daemon=True)
            self._thread.start()

    def _load(self) -> None:
        for attempt in range(10 ** 9):
            try:
                self._memory = load_engine(self.path, self.models_dir)
                break
            except Exception as e:
                self._error = str(e)
                logger.warning("Recallic could not start in this process: %s", e)
                if isinstance(e, ImportError):
                    return  # waiting does not install it
                time.sleep(_RETRY_SECS[min(attempt, len(_RETRY_SECS) - 1)])
        self._error = ""
        self._store_pending()
        self._ready.set()

    def wait(self, timeout: float) -> bool:
        return self._ready.wait(timeout)

    def wait_for_load(self, timeout: float) -> bool:
        """Waits only when it can help: loading from disk takes seconds, a first download minutes."""
        models = Path(os.environ.get("RECALLIC_ONNX_DIR") or self.models_dir)
        if self._error or len(list(models.glob("*/model.onnx"))) < _MODELS:
            timeout = 0
        return self._ready.wait(timeout)

    def _engine(self) -> Any:
        if self._ready.is_set():
            return self._memory
        if self._error:
            raise NotReady(f"Recallic is not running: {self._error}")
        raise NotReady(f"Recallic is still loading (the first start downloads about {DOWNLOAD_MB} MB of models). Memory "
                       "cannot be read yet, so do not conclude that there is no record.")

    # -- messages not stored before exit ---------------------------------------

    def keep_for_later(self, items: list) -> None:
        """Writes store() calls (keyword dicts) to a new file of their own, so that no process needs a lock."""
        if not items:
            return
        folder = Path(self.path) / "pending"
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        name = f"{time.time_ns()}-{uuid.uuid4().hex[:8]}"
        tmp = folder / f"{name}.tmp"
        with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as f:
            f.writelines(json.dumps(item, ensure_ascii=False) + "\n" for item in items)
        os.replace(tmp, folder / f"{name}.jsonl")

    def _store_pending(self) -> None:
        """Stores what earlier runs kept. A file goes only after all of it is stored; two processes reading the same
        one do no harm, since the engine skips a message it already has."""
        for file in sorted((Path(self.path) / "pending").glob("*.jsonl")):
            try:
                for line in file.read_text(encoding="utf-8").splitlines():
                    self._memory.store(**json.loads(line))
                file.unlink(missing_ok=True)
            except Exception as e:
                logger.warning("Recallic could not store the messages kept in %s: %s", file, e)

    # -- the calls the provider makes ------------------------------------------

    def recall(self, query: str, **kwargs) -> dict:
        return self._engine().recall(query, **kwargs)

    def store(self, content: str, **kwargs) -> dict:
        return self._engine().store(content, **kwargs)

    def update(self, memory_id: int, content: str, user_id: Optional[str] = None) -> dict:
        out = self._engine().update(memory_id, content, user_id=user_id)
        if out is None:
            raise NotFound(f"memory {memory_id} not found")
        return out

    def delete(self, memory_id: int, user_id: Optional[str] = None) -> dict:
        out = self._engine().delete(memory_id, user_id=user_id)
        if out is None:
            raise NotFound(f"memory {memory_id} not found")
        return out
