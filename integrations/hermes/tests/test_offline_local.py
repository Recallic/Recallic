"""Offline tests of local storage (the engine inside Hermes), with a stand-in engine: which storage is used, and that
turns go on and no message is lost while the engine loads."""
import json
import sys
import threading
import time
import types

import pytest

from test_offline_format import plugin  # noqa: F401  (the fixture that loads the plugin, with stubs if needed)

ENV = ("RECALLIC_API_KEY", "RECALLIC_URL", "RECALLIC_LOCAL_DIR")


class Engine:
    """The calls of LocalMemory the plugin makes."""

    def __init__(self):
        self.stored, self.recalls = [], 0

    def store(self, content, **kwargs):
        self.stored.append({"content": content, **kwargs})
        return {"status": "stored", "memory_id": len(self.stored)}

    def recall(self, query, **kwargs):
        self.recalls += 1
        return {"status": "CONSISTENT", "memories": [{"id": 1, "content": "I live in Pune.", "timestamp": 1741000000}]}

    def update(self, memory_id, content, user_id=None):
        return {"status": "edited", "memory_id": 2} if memory_id == 1 else None

    def delete(self, memory_id, user_id=None):
        return {} if memory_id == 1 else None


@pytest.fixture
def env(plugin, monkeypatch, tmp_path):  # noqa: F811
    """Settable env vars and recallic.json, a controllable engine load, and no clients from other tests."""
    values, file_cfg = {}, {}
    monkeypatch.setattr(plugin, "get_secret", lambda key, default="": values.get(key, default))
    monkeypatch.setattr(plugin, "read_json_or_empty", lambda path: dict(file_cfg))
    monkeypatch.setattr(plugin, "spawn_context_thread",
                        lambda target, name: threading.Thread(target=target, name=name, daemon=True))
    local = sys.modules[plugin.__name__ + ".local"]
    monkeypatch.setattr(local, "_clients", {})
    monkeypatch.setattr(local, "_RETRY_SECS", (0.01,))
    state = types.SimpleNamespace(values=values, file=file_cfg, engine=Engine(), go=threading.Event(), fail=0,
                                  home=str(tmp_path), local=local)

    def load(path, models_dir, progress=False):
        state.go.wait(10)
        if state.fail:
            state.fail -= 1
            raise RuntimeError("no network")
        return state.engine
    monkeypatch.setattr(local, "load_engine", load)
    yield state
    state.go.set()


def start(plugin, env):  # noqa: F811
    provider = plugin.RecallicMemoryProvider()
    env.file.setdefault("prefetch_wait_secs", 0.2)
    provider.initialize("s", hermes_home=env.home)
    return provider


def until(condition):
    end = time.monotonic() + 5
    while not condition() and time.monotonic() < end:
        time.sleep(0.01)
    assert condition()


@pytest.mark.parametrize("values, file_cfg, storage", [
    ({}, {}, "local"),
    ({"RECALLIC_API_KEY": "k"}, {}, "server"),                                   # installed before local storage existed
    ({"RECALLIC_URL": "http://x"}, {}, "server"),                                # a forgotten key is not a reason to
    ({}, {"base_url": "http://x"}, "server"),                                    # start a second, empty memory
    ({"RECALLIC_API_KEY": "k", "RECALLIC_LOCAL_DIR": "/data"}, {}, "local"),
    ({"RECALLIC_API_KEY": "k"}, {"storage": "local"}, "local"),
    ({}, {"storage": "server"}, "server"),
])
def test_which_storage_is_used(plugin, env, values, file_cfg, storage):  # noqa: F811
    env.values.update(values)
    env.file.update(file_cfg)
    assert plugin._load_config(env.home)["storage"] == storage


def test_default_folders_are_inside_the_profile(plugin, env):  # noqa: F811
    cfg = plugin._load_config(env.home)
    assert cfg["local_dir"] == env.home + "/recallic-data"
    assert cfg["models_dir"] == env.home + "/cache/recallic-models"


def test_turns_go_on_while_the_engine_loads_and_the_queue_is_stored_after(plugin, env):  # noqa: F811
    p = start(plugin, env)
    for _ in range(plugin._BREAKER_THRESHOLD + 2):
        assert p.prefetch(f"Where do I live? {_}") == ""
    p.sync_turn("I live in Pune.", "ok")
    p.sync_turn("I have a dog.", "ok")
    found = json.loads(p.handle_tool_call("recallic_search", {"query": "Where do I live?"}))
    assert "still loading" in found["error"] and "do not conclude" in found["error"]
    assert not p._breaker_open() and env.engine.stored == []
    env.go.set()
    assert p.flush(5)
    assert [m["content"] for m in env.engine.stored] == ["I live in Pune.", "I have a dog."]
    assert "I live in Pune." in p.prefetch("Where do I live?")


def test_messages_are_kept_when_hermes_closes_before_the_engine_is_ready(plugin, env):  # noqa: F811
    p = start(plugin, env)
    p.sync_turn("I live in Pune.", "ok")
    p.sync_turn("I have a dog.", "ok")
    began = time.monotonic()
    p.shutdown()
    assert time.monotonic() - began < 3 and env.engine.stored == []
    kept = list((__import__("pathlib").Path(env.home) / "recallic-data" / "pending").iterdir())
    assert len(kept) == 1 and kept[0].stat().st_mode & 0o077 == 0
    env.local._clients.clear()  # the next start of Hermes
    env.go.set()
    start(plugin, env)
    until(lambda: not kept[0].exists())
    assert [m["content"] for m in env.engine.stored][:2] == ["I live in Pune.", "I have a dog."]
    assert env.engine.stored[0]["user_id"] == "hermes-user" and env.engine.stored[0]["timestamp"]


def test_a_failed_load_is_tried_again(plugin, env):  # noqa: F811
    env.fail = 2
    env.go.set()
    p = start(plugin, env)
    until(lambda: p._local.wait(0))
    assert "I live in Pune." in p.prefetch("Where do I live?")


def test_update_and_delete_report_a_missing_memory(plugin, env):  # noqa: F811
    env.go.set()
    p = start(plugin, env)
    assert p._local.wait(5)
    assert json.loads(p.handle_tool_call("recallic_update", {"memory_id": "1", "text": "x"}))["memory_id"] == "2"
    for tool, args in (("recallic_update", {"memory_id": "9", "text": "x"}), ("recallic_delete", {"memory_id": "9"})):
        assert json.loads(p.handle_tool_call(tool, args))["error"] == "Memory not found: 9"


def test_sessions_of_one_process_share_the_engine(plugin, env):  # noqa: F811
    assert start(plugin, env)._local is start(plugin, env)._local
