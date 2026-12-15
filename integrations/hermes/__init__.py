"""Recallic memory provider for Hermes Agent (MemoryProvider interface).

Long-term memory on this machine (the engine runs inside Hermes: no server, no key) or on a self-hosted Recallic
server. Storing and recalling make no LLM calls. When Recallic is
not sure its memories answer the message, the model still gets them (each dated) with a note to say it has no record
if none does (keep_on_decline, on by default); when no memory comes back at all, the model is told there is no record.

With a RECALLIC_API_KEY or RECALLIC_URL the server is used, without either the local engine (local.py); `storage`
("local" or "server") decides it explicitly. Secrets live in $HERMES_HOME/.env (RECALLIC_API_KEY); other settings in
$HERMES_HOME/recallic.json: storage, local_dir, base_url, user_id (unset -> gateway-native id), agent_id, mode, limit,
memory_type, keep_on_decline. RECALLIC_* env vars are the defaults; non-empty file settings override them.
"""

from __future__ import annotations

import atexit
import importlib.util
import json
import logging
import os
import queue
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from agent.memory_provider import MemoryProvider, RecallStatus, spawn_context_thread
from agent.secret_scope import get_secret
from tools.registry import tool_error
from utils import atomic_json_write, read_json_or_empty

from .local import DOWNLOAD_MB, NotReady, load_engine, open_client

logger = logging.getLogger(__name__)

# After _BREAKER_THRESHOLD consecutive failures, pause calls for _BREAKER_COOLDOWN_SECS (a down server must not
# stall every turn).
_BREAKER_THRESHOLD, _BREAKER_COOLDOWN_SECS = 5, 120
# Same placeholder as the mem0 provider: means "no operator-configured user_id", so gateway-native ids win.
_DEFAULT_USER_ID = "hermes-user"
_DEFAULTS = {"base_url": "http://localhost:8000", "agent_id": "hermes", "limit": 5, "memory_type": "private",
             "prefetch_wait_secs": 5.0, "timeout": 30.0, "store_turns": True, "tell_model_on_decline": True,
             "keep_on_decline": True}
_STORAGE = ("local", "server")
_MODES = ("cautious", "cautious_lite", "balanced", "helpful")
_SHUTDOWN_MARGIN_SECS = 5.0  # shutdown waits for queued stores at most the network timeout plus this
_MAX_QUERY_CHARS, _MAX_STORE_CHARS = 2000, 20000

HEADER = "## Recallic Memory\nThings this user told you before (newest facts win; use only what bears on their message):"
VALIDITY = "(Each memory is dated. A fact stays true until a later memory changes it.)"
NOT_SURE = ("Recallic is not sure these answer the message: if none of them does, say you don't have a record of it "
            "rather than guess.")
DECLINE_NOTE = ("## Recallic Memory\nNone of this user's earlier messages answers their latest message. If it depends "
                "on something they would have told you before, say you don't have a record of it rather than guess.")
NO_RECORD = "No record of this in memory. Tell the user you don't have it rather than guess."


def _truthy(value: Any) -> bool:
    return value.strip().lower() in ("true", "1", "yes", "on") if isinstance(value, str) else bool(value)


def _load_config(hermes_home: Optional[str] = None) -> dict:
    """Env vars provide defaults; $HERMES_HOME/recallic.json overrides individual keys."""
    if hermes_home is None:
        from hermes_constants import get_hermes_home
        hermes_home = str(get_hermes_home())
    config: Dict[str, Any] = dict(_DEFAULTS)
    config["base_url"] = get_secret("RECALLIC_URL", "") or _DEFAULTS["base_url"]
    config["agent_id"] = get_secret("RECALLIC_AGENT_ID", "") or _DEFAULTS["agent_id"]
    if user_id := get_secret("RECALLIC_USER_ID", ""):  # only when configured: initialize() falls back to the gateway id
        config["user_id"] = user_id
    if mode := get_secret("RECALLIC_MODE", ""):
        config["mode"] = mode
    file_cfg = read_json_or_empty(Path(hermes_home) / "recallic.json")
    config.update({k: v for k, v in file_cfg.items() if v is not None and v != ""})
    if not config.get("api_key"):
        config["api_key"] = get_secret("RECALLIC_API_KEY", "") or ""
    local_dir = config.get("local_dir") or get_secret("RECALLIC_LOCAL_DIR", "")
    storage = str(config.get("storage") or "").strip().lower()
    if storage not in _STORAGE:  # not chosen: a configured server is used as before, else this machine
        server = config["api_key"] or file_cfg.get("base_url") or get_secret("RECALLIC_URL", "")
        storage = "server" if server and not local_dir else "local"
    config["storage"] = storage
    config["local_dir"] = os.path.abspath(os.path.join(hermes_home, os.path.expanduser(local_dir or "recallic-data")))
    # cache/ is what `hermes backup` leaves out: the memories are backed up, the downloaded models are not
    config["models_dir"] = os.path.join(hermes_home, "cache", "recallic-models")
    return config


def _engine_installed() -> bool:
    return importlib.util.find_spec("recallic_engine") is not None


def _when(ts: Any) -> str:
    try:
        return datetime.fromtimestamp(float(ts), tz=timezone.utc).strftime("%d %b %Y")
    except (TypeError, ValueError, OverflowError, OSError):
        return ""


def _answered(out: Any) -> bool:
    """Recallic found memories that answer the query. Anything else (ABSTAINED, NO_MATCH) is a decline."""
    return isinstance(out, dict) and out.get("status") == "CONSISTENT" and bool(out.get("memories"))


def _has_memories(out: Any) -> bool:
    """The result carries memories, whatever its status (a decline made with keep_on_decline can)."""
    return isinstance(out, dict) and bool(out.get("memories"))


def _memory_text(m: dict) -> str:
    return m.get("content_resolved") or m.get("content", "")


def _notes(m: dict) -> str:
    """What Recallic noticed about a memory: a later memory that may replace it, and the same words said again."""
    out = ""
    newer = m.get("may_be_replaced_by")
    if isinstance(newer, dict) and newer.get("id") is not None:
        when = _when(newer.get("timestamp"))
        out += f" (a later memory{(' from ' + when) if when else ''} may replace this)"
    rep = m.get("repeats")
    if isinstance(rep, dict) and rep.get("ids"):
        when = _when(rep.get("last_said"))
        out += f" (said {len(rep['ids']) + 1} times{(', last ' + when) if when else ''})"
    return out


def format_memories(out: dict, limit: int = 5, tell_model_on_decline: bool = True) -> str:
    """A recall result as context for the model: the dated memories (with a "not sure" note when Recallic declined),
    or, when no memory came back, the no-record note."""
    if not _has_memories(out):
        return DECLINE_NOTE if tell_model_on_decline else ""
    lines = [HEADER, VALIDITY]
    for m in out["memories"][:limit]:
        when = _when(m.get("timestamp"))
        lines.append(f"- {('[' + when + '] ') if when else ''}{_memory_text(m)}{_notes(m)}")
    computed = out.get("computed_answer")
    if computed and computed.get("text"):
        lines.append(f"Worked out from these memories: {computed['text']} "
                     f"({(out.get('receipt') or {}).get('computed', '')}).")
    if out.get("status") != "CONSISTENT":
        lines.append(NOT_SURE)
    return "\n".join(lines)


def _schema(name: str, description: str, properties: dict, required: list) -> dict:
    props = {k: {"type": t, "description": d} for k, (t, d) in properties.items()}
    return {"name": name, "description": description,
            "parameters": {"type": "object", "properties": props, "required": required}}


TOOL_SCHEMAS = [
    _schema("recallic_search", "Look up what this user told you in earlier conversations (their life, plans, "
            "preferences, people, projects, past decisions). Returns dated memories (a fact stays true until a later "
            "memory changes it); when Recallic is not sure they answer, or finds none, it says so, and if none "
            "answers you should tell the user you have no record rather than guess.",
            {"query": ("string", "The question to answer from memory, in plain words."),
             "top_k": ("integer", "Max memories to return (default: 5, max: 50).")}, ["query"]),
    _schema("recallic_add", "Remember a durable fact the user told you about themselves, in their words (e.g. "
            "'I moved to Pune in March'). Skip chit-chat and facts already stored.",
            {"content": ("string", "The fact to store.")}, ["content"]),
    _schema("recallic_update", "Replace the text of a memory by its ID (from a recallic_search result) when a stored "
            "fact was wrong. A fact that changed over time can simply be added: newer facts win.",
            {"memory_id": ("string", "Memory ID to update."), "text": ("string", "New text.")}, ["memory_id", "text"]),
    _schema("recallic_delete", "Delete a memory by its ID (from a recallic_search result), e.g. when the user asks "
            "you to forget it.", {"memory_id": ("string", "Memory ID to delete.")}, ["memory_id"]),
]

_PROMPT_BODY = (
    "You have long-term memory of this user from past conversations. Relevant memories, or a note that there is no "
    "record, are added to the user's message each turn. Call recallic_search for anything else that may depend on "
    "earlier conversations. When it finds no record, say you don't know rather than guess.\n"
    "Tools: recallic_search to look things up, recallic_add to store a fact, recallic_update and recallic_delete to "
    "manage a memory by ID."
)


class RecallicMemoryProvider(MemoryProvider):
    """Recallic memory: on this machine or self-hosted, no LLM calls for memory, says when it has no record."""

    def __init__(self, client: Any = None):
        self._client = client  # a recallic.Memory (tests may inject one); built in initialize() otherwise
        self._injected_client = client is not None
        self._config: Dict[str, Any] = {}
        self._user_id, self._agent_id, self._channel = _DEFAULT_USER_ID, _DEFAULTS["agent_id"], "cli"
        self._mode: Optional[str] = None
        self._limit, self._memory_type = _DEFAULTS["limit"], _DEFAULTS["memory_type"]
        self._prefetch_wait, self._store_turns, self._tell_on_decline = _DEFAULTS["prefetch_wait_secs"], True, True
        self._keep_on_decline = True
        self._writes_enabled = True
        self._timeout = _DEFAULTS["timeout"]
        self._init_error = ""
        self._prefetch_query, self._prefetch_result, self._prefetch_done = "", "", False
        self._prefetch_count = 0
        self._prefetch_thread: Optional[threading.Thread] = None
        self._last_recall_count: Optional[int] = None
        self._writes: "queue.Queue[Optional[tuple]]" = queue.Queue()
        self._writer: Optional[threading.Thread] = None
        self._local: Any = None  # the LocalClient when the engine runs in this process (then also self._client)
        self._closing = threading.Event()
        self._atexit_registered = False
        self._consecutive_failures, self._breaker_open_until = 0, 0.0
        self._breaker_lock, self._prefetch_lock, self._writer_lock = threading.Lock(), threading.Lock(), threading.Lock()

    @property
    def name(self) -> str:
        return "recallic"

    # -- config / setup ------------------------------------------------------

    def is_available(self) -> bool:  # config and installed packages only, no network
        if self._injected_client:
            return True
        cfg = _load_config()
        return _engine_installed() if cfg["storage"] == "local" else bool(cfg.get("api_key"))

    def unavailable_reason(self) -> str:
        if _load_config()["storage"] == "local":
            return ("Recallic's engine is not installed in Hermes's environment: run `hermes plugins enable recallic` and "
                    "answer y to its dependencies, then restart Hermes.")
        return ("Set RECALLIC_API_KEY (a Recallic key with role `service`) in this profile's .env, or run "
                "`hermes memory setup recallic`.")

    def get_config_schema(self) -> List[Dict[str, Any]]:
        server = {"storage": "server"}
        return [
            {"key": "storage", "description": "Where memories are kept: local (this machine, no server or key) or server",
             "choices": list(_STORAGE), "default": "local"},
            {"key": "api_key", "description": "Recallic API key (role `service`)", "secret": True,
             "env_var": "RECALLIC_API_KEY", "url": "https://www.recallic.com", "when": server},
            {"key": "base_url", "description": "Recallic server URL", "default": _DEFAULTS["base_url"],
             "env_var": "RECALLIC_URL", "when": server},
            {"key": "user_id", "description": "User identifier", "default": _DEFAULT_USER_ID},
            {"key": "agent_id", "description": "Agent identifier", "default": _DEFAULTS["agent_id"]},
        ]  # local_dir, mode, limit, memory_type and the rest: recallic.json (see README)

    def post_setup(self, hermes_home: str, config: dict) -> None:
        """`hermes memory setup recallic`: asks where to keep memories, offers the model download, activates. Without a
        terminal it asks nothing and activates what is configured (by default: this machine)."""
        from hermes_cli.config import load_config, save_config, save_env_value
        cfg = _load_config(hermes_home)
        storage, ask = cfg["storage"], sys.stdin is not None and sys.stdin.isatty()
        try:
            if ask:
                print("\n  Where should Recallic keep memories?")
                print("    1) On this machine: no server, no key")
                print("    2) On a Recallic server you run")
                default = "1" if storage == "local" else "2"
                storage = "server" if (input(f"  Choice [{default}]: ").strip() or default) == "2" else "local"
            values = {"storage": storage}
            if ask and storage == "server":
                values["base_url"] = input(f"  Server URL [{cfg['base_url']}]: ").strip() or cfg["base_url"]
                from getpass import getpass
                kept = " (Enter keeps the current one)" if cfg.get("api_key") else ""
                if key := getpass(f"  API key, role `service`{kept}: ").strip():
                    save_env_value("RECALLIC_API_KEY", key)
            download = storage == "local" and ask and _engine_installed() and input(
                f"  Download the models now (about {DOWNLOAD_MB} MB, once)? [Y/n]: ").strip().lower() not in ("n", "no")
        except (EOFError, KeyboardInterrupt):
            print("\n  Setup cancelled; nothing was changed.\n")
            return
        self.save_config(values, hermes_home)
        current = load_config()  # read again: the questions may have taken a while
        if not isinstance(current.get("memory"), dict):
            current["memory"] = {}
        current["memory"]["provider"] = self.name
        save_config(current)
        print(f"\n  ✓ Memory provider: {self.name} ({storage})")
        if storage == "local":
            print(f"  Memories are kept in {cfg['local_dir']}")
            if download:
                try:
                    load_engine(cfg["local_dir"], cfg["models_dir"], progress=True)
                    print("  ✓ Models ready")
                except (Exception, KeyboardInterrupt) as e:
                    print(f"  Models not ready ({e or 'stopped'}); Hermes downloads them in the background instead.")
            else:
                print(f"  The first session downloads the models in the background (about {DOWNLOAD_MB} MB, once).")
        if storage == "local" and not _engine_installed():  # installed a moment ago, or declined
            print("  If `hermes memory status` then says it is not available, run `hermes plugins enable recallic`.")
        print("  Start a new session to use it.\n")

    def save_config(self, values: Dict[str, Any], hermes_home: str) -> None:
        """Merge-write non-secret settings to $HERMES_HOME/recallic.json."""
        path = Path(hermes_home) / "recallic.json"
        values = {k: v for k, v in values.items() if k != "api_key"}
        atomic_json_write(path, {**read_json_or_empty(path), **values}, mode=0o600)

    # -- lifecycle -----------------------------------------------------------

    def initialize(self, session_id: str, **kwargs) -> None:
        self._config = cfg = _load_config(kwargs.get("hermes_home"))
        # user_id precedence (as in the mem0 provider): configured (env / recallic.json) > gateway-native id >
        # placeholder. The literal placeholder counts as unset, so setup-wizard users still get gateway ids.
        configured = cfg.get("user_id")
        self._user_id = str((None if configured == _DEFAULT_USER_ID else configured)
                            or kwargs.get("user_id") or _DEFAULT_USER_ID)
        self._agent_id = str(cfg.get("agent_id") or _DEFAULTS["agent_id"])
        self._channel = kwargs.get("platform") or "cli"
        mode = str(cfg.get("mode") or "").strip().lower()
        self._mode = mode if mode in _MODES else None
        self._memory_type = "shared" if str(cfg.get("memory_type")).lower() == "shared" else "private"
        try:
            self._limit = max(1, min(int(cfg.get("limit")), 50))
        except (TypeError, ValueError):
            self._limit = _DEFAULTS["limit"]
        try:
            self._prefetch_wait = max(0.1, float(cfg.get("prefetch_wait_secs")))
        except (TypeError, ValueError):
            self._prefetch_wait = _DEFAULTS["prefetch_wait_secs"]
        self._store_turns = _truthy(cfg.get("store_turns", True))
        self._tell_on_decline = _truthy(cfg.get("tell_model_on_decline", True))
        self._keep_on_decline = _truthy(cfg.get("keep_on_decline", True))
        # Cron runs, subagents and flush agents read memory but never write what they were told.
        self._writes_enabled = kwargs.get("agent_context", "primary") in ("primary", None, "")
        try:
            self._timeout = max(0.1, float(cfg.get("timeout") or _DEFAULTS["timeout"]))
        except (TypeError, ValueError):
            self._timeout = _DEFAULTS["timeout"]
        self._closing.clear()
        if not self._injected_client and cfg["storage"] == "local":
            self._client = self._local = open_client(cfg["local_dir"], cfg["models_dir"])
        elif not self._injected_client:
            self._local = None
            try:
                from recallic import Memory
                self._client = Memory(api_key=cfg.get("api_key", ""), base_url=str(cfg.get("base_url")),
                                      timeout=self._timeout)
            except Exception as e:  # missing key or SDK: tools report it, turns run without memory
                logger.error("Recallic client failed to initialize: %s", e)
                self._init_error, self._client = str(e), None
        if self._client is not None and not self._atexit_registered:
            atexit.register(self.shutdown)
            self._atexit_registered = True

    def system_prompt_block(self) -> str:
        return f"# Recallic Memory\nActive. User: {self._user_id}.\n{_PROMPT_BODY}"

    # -- circuit breaker -----------------------------------------------------

    def _breaker_open(self) -> bool:
        with self._breaker_lock:
            if self._consecutive_failures >= _BREAKER_THRESHOLD and time.monotonic() < self._breaker_open_until:
                return True
            if self._consecutive_failures >= _BREAKER_THRESHOLD:
                self._consecutive_failures = 0
            return False

    def _record(self, ok: bool) -> None:
        with self._breaker_lock:
            self._consecutive_failures = 0 if ok else self._consecutive_failures + 1
            tripped = not ok and self._consecutive_failures == _BREAKER_THRESHOLD
            if tripped:
                self._breaker_open_until = time.monotonic() + _BREAKER_COOLDOWN_SECS
        if tripped:
            logger.warning("Recallic unreachable %d times in a row; pausing calls for %ds.",
                           _BREAKER_THRESHOLD, _BREAKER_COOLDOWN_SECS)

    def _try(self, call, what: str):
        try:
            result = call()
        except NotReady as e:  # still loading: not a failure, the turn goes ahead without memory
            logger.info("Recallic %s skipped: %s", what, e)
            return None
        except Exception as e:
            self._record(False)
            logger.warning("Recallic %s failed: %s", what, e)
            return None
        self._record(True)
        return result

    # -- recall (prefetch) ---------------------------------------------------

    def _recall(self, query: str, limit: Optional[int] = None) -> dict:
        return self._client.recall(query[:_MAX_QUERY_CHARS], limit=limit or self._limit, agent_id=self._agent_id,
                                   user_id=self._user_id, mode=self._mode, keep_on_decline=self._keep_on_decline)

    def on_turn_start(self, turn_number: int, message: str, **kwargs) -> None:
        self._start_prefetch(message)

    def _start_prefetch(self, query: str) -> None:
        client = self._client
        if not query or not query.strip() or client is None or self._breaker_open():
            return

        def _run():
            if self._local is not None:
                self._local.wait_for_load(self._prefetch_wait)
            out = self._try(lambda: self._recall(query), "recall")
            body = "" if out is None else format_memories(out, self._limit, self._tell_on_decline)
            count = len(out["memories"][:self._limit]) if _has_memories(out) else 0
            with self._prefetch_lock:
                if self._prefetch_query == query:
                    self._prefetch_result, self._prefetch_done = body, True
                    self._prefetch_count = count

        with self._prefetch_lock:
            running = self._prefetch_thread is not None and self._prefetch_thread.is_alive()
            if self._prefetch_query == query and (self._prefetch_done or running):
                return
            self._prefetch_query, self._prefetch_result, self._prefetch_done = query, "", False
            self._prefetch_count = 0
            self._prefetch_thread = spawn_context_thread(_run, name="recallic-prefetch")
            self._prefetch_thread.start()

    def _consume_prefetch(self, query: str) -> Optional[str]:
        with self._prefetch_lock:
            if self._prefetch_query != query or not self._prefetch_done:
                return None
            result, self._prefetch_result, self._prefetch_done = self._prefetch_result, "", False
            self._last_recall_count = self._prefetch_count
            return result

    def prefetch(self, query: str, *, session_id: str = "") -> str:
        """Recalled context for the current message (started in on_turn_start), waiting briefly for it."""
        self._last_recall_count = None
        if (cached := self._consume_prefetch(query)) is not None:
            return cached
        self._start_prefetch(query)
        with self._prefetch_lock:
            thread = self._prefetch_thread if self._prefetch_query == query else None
        if thread:
            thread.join(timeout=self._prefetch_wait)
        return self._consume_prefetch(query) or ""  # slow server: nothing injected; recallic_search still works

    def recall_status(self) -> Optional[RecallStatus]:
        count = self._last_recall_count
        return RecallStatus(provider_label="Recallic", count=count) if count else None

    # -- writes (sync_turn) --------------------------------------------------

    def _store_args(self, content: str, source: str, timestamp: Optional[float] = None) -> dict:
        return {"content": content[:_MAX_STORE_CHARS], "agent_id": self._agent_id, "memory_type": self._memory_type,
                "user_id": self._user_id, "timestamp": timestamp,
                "metadata": {"speaker": "User", "source": source, "channel": self._channel}}

    def _store(self, content: str, source: str, timestamp: Optional[float] = None) -> dict:
        return self._client.store(**self._store_args(content, source, timestamp))

    def _keep_unstored(self, item: tuple) -> bool:
        """Local engine only: waits until it has loaded. False: ready, store normally. True: Hermes is closing first, so
        this message and the ones queued after it were written to disk for the next start."""
        if self._local is None:
            return False
        while not self._local.wait(0.2):
            if self._closing.is_set():
                items = [item]
                while True:
                    try:
                        queued = self._writes.get_nowait()
                    except queue.Empty:
                        break
                    self._writes.task_done()
                    if queued is not None:
                        items.append(queued)
                self._local.keep_for_later([self._store_args(text, "hermes", ts) for text, ts in items])
                return True
        return False

    def _writer_loop(self) -> None:
        while True:
            item = self._writes.get()
            try:
                if item is None:
                    return
                if self._keep_unstored(item):
                    return
                content, timestamp = item
                if self._client is not None and not self._breaker_open():
                    self._try(lambda: self._store(content, "hermes", timestamp), "store")
            except Exception as e:  # the disk is full, say: never end the writer over one message
                logger.warning("Recallic could not keep a message: %s", e)
            finally:
                self._writes.task_done()

    def sync_turn(self, user_content: str, assistant_content: str, *, session_id: str = "", **kwargs) -> None:
        """Queue the user's message for storing (non-blocking, in order). Recallic keeps what the user said; the
        assistant's reply is not stored, so the model's own guesses never become memories."""
        if not (self._store_turns and self._writes_enabled) or self._client is None or self._breaker_open():
            return
        text = (user_content or "").strip()
        if not text:
            return
        with self._writer_lock:
            if self._writer is None or not self._writer.is_alive():
                self._writer = spawn_context_thread(self._writer_loop, name="recallic-writer")
                self._writer.start()
            self._writes.put((text, time.time()))

    def flush(self, timeout: Optional[float] = None) -> bool:
        """Wait until queued stores are written (True) or ``timeout`` passes (False)."""
        deadline = None if timeout is None else time.monotonic() + timeout
        while self._writes.unfinished_tasks:
            if deadline is not None and time.monotonic() > deadline:
                return False
            time.sleep(0.05)
        return True

    # -- tools ---------------------------------------------------------------

    def get_tool_schemas(self) -> List[Dict[str, Any]]:
        return list(TOOL_SCHEMAS)

    def _tool_search(self, args: dict) -> str:
        top_k = max(1, min(int(args.get("top_k") or self._limit), 50))
        out = self._recall(args["query"], top_k)
        if not _has_memories(out):  # nothing came back: just the fact that there is no record
            return json.dumps({"result": NO_RECORD, "status": out.get("status")})
        items = [{"id": str(m.get("id")), "memory": _memory_text(m), "date": _when(m.get("timestamp"))}
                 for m in out["memories"][:top_k]]
        result: Dict[str, Any] = {"results": items, "count": len(items), "note": VALIDITY}
        if not _answered(out):  # a decline kept with keep_on_decline: the memories, flagged as maybe not answering
            result["status"] = out.get("status")
            result["note"] = f"{VALIDITY} {NOT_SURE}"
        answer = out.get("answer") or {}
        if isinstance(answer, dict) and answer.get("text"):
            result["answer"] = answer["text"]
        computed = out.get("computed_answer") or {}
        if computed.get("text"):
            result["computed_answer"] = computed["text"]
        return json.dumps(result)

    def _tool_add(self, args: dict) -> str:
        if not self._writes_enabled:
            return tool_error("Memory writes are off for this agent context (cron/subagent).")
        res = self._store(args["content"].strip(), "hermes-tool")
        status = res.get("status")
        msg = {"stored": "Fact stored.", "skipped_duplicate": "Already remembered."}.get(status, f"Not stored ({status}).")
        return json.dumps({"result": msg, "memory_id": str(res.get("memory_id")) if res.get("memory_id") else None})

    def _tool_update(self, args: dict) -> str:
        res = self._client.update(int(args["memory_id"]), args["text"].strip(), user_id=self._user_id)
        return json.dumps({"result": res.get("status"), "memory_id": str(res.get("memory_id"))})

    def _tool_delete(self, args: dict) -> str:
        self._client.delete(int(args["memory_id"]), user_id=self._user_id)
        return json.dumps({"result": "Memory deleted."})

    _TOOL_HANDLERS = {
        "recallic_search": (("query",), "Search failed", _tool_search),
        "recallic_add": (("content",), "Failed to store", _tool_add),
        "recallic_update": (("memory_id", "text"), "Update failed", _tool_update),
        "recallic_delete": (("memory_id",), "Delete failed", _tool_delete),
    }

    def handle_tool_call(self, tool_name: str, args: Dict[str, Any], **kwargs) -> str:
        if tool_name not in self._TOOL_HANDLERS:
            return tool_error(f"Unknown tool: {tool_name}")
        if self._client is None:
            return tool_error(f"Recallic is not initialized: {self._init_error or 'no API key'}.")
        if self._breaker_open():
            return tool_error("Recallic is temporarily unreachable (several failures in a row); it retries shortly.")
        if not isinstance(args, dict):
            return tool_error("Tool arguments must be an object")
        required, label, body = self._TOOL_HANDLERS[tool_name]
        if missing := next((k for k in required if not str(args.get(k) or "").strip()), None):
            return tool_error(f"Missing or invalid required parameter: {missing}")
        try:
            if "memory_id" in args:
                int(args["memory_id"])
            if "top_k" in args and args["top_k"] is not None:
                int(args["top_k"])
        except (TypeError, ValueError):
            return tool_error("memory_id and top_k must be integers")
        if self._local is not None:
            self._local.wait_for_load(self._prefetch_wait)
        try:
            result = body(self, args)
        except NotReady as e:
            return tool_error(str(e))
        except Exception as e:
            status = getattr(e, "status", None)
            if status in (403, 404) and "memory_id" in args:
                return tool_error(f"Memory not found: {args['memory_id']}")
            if status is None or status >= 500:
                self._record(False)
            return tool_error(f"{label}: {e}")
        self._record(True)
        return result

    # -- shutdown ------------------------------------------------------------

    def shutdown(self) -> None:
        """Finish queued stores, then stop the writer. The wait is bounded (the client's network timeout plus a
        small margin), so a long queue against a slow server cannot stall exit; stores still queued then are
        dropped (the writer is a daemon thread) and logged. A local engine that has not loaded yet is not waited for:
        its queue is written to disk and stored at the next start."""
        self._closing.set()
        thread = self._prefetch_thread
        if thread and thread.is_alive():
            thread.join(timeout=self._prefetch_wait)
        with self._writer_lock:
            writer = self._writer
            if writer is not None and writer.is_alive():
                self._writes.put(None)
            self._writer = None
        if writer is not None:
            writer.join(timeout=self._timeout + _SHUTDOWN_MARGIN_SECS)
            if writer.is_alive():
                logger.warning("Recallic: shutdown stopped waiting; %d queued store(s) not written",
                               max(0, self._writes.qsize() - 1))


def register(ctx) -> None:
    """Register Recallic as a memory provider plugin (a new instance per load)."""
    ctx.register_memory_provider(RecallicMemoryProvider())
