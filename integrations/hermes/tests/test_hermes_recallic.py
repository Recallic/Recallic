"""
Live tests against a running Recallic, through Hermes Agent's own memory-provider machinery:

    RECALLIC_URL=http://127.0.0.1:8000 RECALLIC_SERVICE_KEY=rx_... <hermes python> -m pytest tests

Each test installs this directory as a user plugin in a temporary HERMES_HOME ($HERMES_HOME/plugins/recallic, where
`hermes plugins install` puts it), loads it the way agent start-up does (`resolve_memory_provider`, which discovers,
imports and calls `register(ctx)`), and drives it through a real `MemoryManager`: on_turn_start -> prefetch_all ->
sync_all per turn, tools via handle_tool_call, shutdown_all. Only the model is absent: the tests look at exactly what
Hermes would add to the model's context.
"""
import json
import os
import shutil
import uuid
from pathlib import Path

import pytest

URL, KEY = os.environ.get("RECALLIC_URL"), os.environ.get("RECALLIC_SERVICE_KEY")
pytestmark = pytest.mark.skipif(not (URL and KEY), reason="needs RECALLIC_URL and RECALLIC_SERVICE_KEY")
pytest.importorskip("agent.memory_provider", reason="run with Hermes Agent's Python (hermes-agent importable)")

from agent.agent_init_memory_provider import resolve_memory_provider  # noqa: E402
from agent.memory_manager import MemoryManager  # noqa: E402

PLUGIN_DIR = Path(__file__).resolve().parents[1]
FACT = "I moved to Pune in March, and my sister Mira is a pediatrician in Goa."
DECLINE = "None of this user's earlier messages answers their latest message"
NOT_SURE = "Recallic is not sure these answer the message"
VALIDITY = "A fact stays true until a later memory changes it."


@pytest.fixture
def home(tmp_path, monkeypatch):
    home = tmp_path / "hermes-home"
    shutil.copytree(PLUGIN_DIR, home / "plugins" / "recallic",
                    ignore=shutil.ignore_patterns("tests", "__pycache__", ".pytest_cache"))
    (home / "config.yaml").write_text("memory:\n  provider: recallic\n")
    # Recallic's first store or recall after a while can take a few seconds on a small machine.
    (home / "recallic.json").write_text(json.dumps({"prefetch_wait_secs": 7.5, "timeout": 120}))
    monkeypatch.setenv("HERMES_HOME", str(home))
    monkeypatch.setenv("RECALLIC_API_KEY", KEY)
    monkeypatch.setenv("RECALLIC_URL", URL)
    for var in ("RECALLIC_USER_ID", "RECALLIC_AGENT_ID", "RECALLIC_MODE"):
        monkeypatch.delenv(var, raising=False)
    return home


def _user():
    return f"hermes-{uuid.uuid4().hex[:8]}"


def _agent(home, user, **init):
    """What Hermes does at agent start for `memory.provider: recallic` (gateway passes the chat user's id)."""
    provider = resolve_memory_provider("recallic")
    assert provider is not None and provider.name == "recallic"
    mgr = MemoryManager()
    mgr.add_provider(provider)
    mgr.initialize_all(session_id=uuid.uuid4().hex, platform="telegram", hermes_home=str(home), user_id=user, **init)
    return mgr, provider


def _turn(mgr, n, text, reply="ok"):
    """One turn as the agent loop runs it; returns what Hermes adds to the model's context."""
    mgr.on_turn_start(n, text)
    context = mgr.prefetch_all(text)
    mgr.sync_all(text, reply)
    return context


def _done(mgr, provider):
    assert mgr.flush_pending(timeout=120)
    assert provider.flush(timeout=120)


def _search(mgr, query):
    return json.loads(mgr.handle_tool_call("recallic_search", {"query": query}))


@pytest.fixture
def remembered(home):
    """A user who told the agent FACT in an earlier session (stored by sync_turn, then the session ended)."""
    user = _user()
    mgr, provider = _agent(home, user)
    _turn(mgr, 1, FACT, reply="Noted!")
    _done(mgr, provider)
    mgr.shutdown_all()
    return user


def test_store_then_recall_in_a_new_session(home, remembered):
    mgr, provider = _agent(home, remembered)
    context = _turn(mgr, 1, "Which city did I move to?")
    assert "Pune" in context and DECLINE not in context
    assert "Recallic" in mgr.describe_recall()            # the recall indicator Hermes shows the user

    found = _search(mgr, "Which city did I move to?")
    assert found["count"] >= 1 and any("Pune" in r["memory"] for r in found["results"])
    mgr.shutdown_all()


def test_another_user_gets_nothing(home, remembered):
    mgr, _ = _agent(home, _user())
    context = _turn(mgr, 1, "Which city did I move to?")
    assert "Pune" not in context and DECLINE in context
    assert mgr.describe_recall() == ""

    found = _search(mgr, "Which city did I move to?")
    assert "results" not in found and "No record" in found["result"]
    mgr.shutdown_all()


def test_decline_keeps_memories_with_a_not_sure_note(home, remembered):
    mgr, _ = _agent(home, remembered)
    context = _turn(mgr, 1, "What is my brother's name?")   # never said; a sister and a city are near-misses
    assert NOT_SURE in context and VALIDITY in context and DECLINE not in context
    assert "Mira" in context                                 # keep_on_decline (default): the memories still come back

    found = _search(mgr, "What is my brother's name?")
    assert found["count"] >= 1 and NOT_SURE in found["note"]
    mgr.shutdown_all()


def test_decline_without_keep_on_decline_gives_no_near_misses(home, remembered):
    cfg = json.loads((home / "recallic.json").read_text())
    (home / "recallic.json").write_text(json.dumps({**cfg, "keep_on_decline": False}))
    mgr, _ = _agent(home, remembered)
    context = _turn(mgr, 1, "What is my brother's name?")
    assert DECLINE in context
    assert "Mira" not in context and "Pune" not in context

    found = _search(mgr, "What is my brother's name?")
    assert "results" not in found and "No record" in found["result"]
    assert "Mira" not in json.dumps(found)
    mgr.shutdown_all()


def test_tools_add_update_delete(home):
    user, stranger = _user(), _user()
    mgr, _ = _agent(home, user)
    tool_names = {s["name"] for s in mgr.get_all_tool_schemas()}
    assert {"recallic_search", "recallic_add", "recallic_update", "recallic_delete"} <= tool_names

    added = json.loads(mgr.handle_tool_call("recallic_add", {"content": "My favourite tea is oolong."}))
    assert added["result"] == "Fact stored."
    found = _search(mgr, "What is my favourite tea?")
    hit = next(r for r in found["results"] if "oolong" in r["memory"])

    other, _ = _agent(home, stranger)                        # another user cannot touch it
    refused = json.loads(other.handle_tool_call("recallic_delete", {"memory_id": hit["id"]}))
    assert "error" in refused
    refused = json.loads(other.handle_tool_call("recallic_update", {"memory_id": hit["id"], "text": "I hate tea."}))
    assert "error" in refused
    other.shutdown_all()

    updated = json.loads(mgr.handle_tool_call("recallic_update", {"memory_id": hit["id"],
                                                                  "text": "My favourite tea is sencha."}))
    assert updated["result"] in ("edited", "merged")
    found = _search(mgr, "What is my favourite tea?")
    new = next(r for r in found["results"] if "sencha" in r["memory"])
    assert not any("oolong" in r["memory"] for r in found["results"])

    assert json.loads(mgr.handle_tool_call("recallic_delete", {"memory_id": new["id"]}))["result"] == "Memory deleted."
    assert "sencha" not in json.dumps(_search(mgr, "What is my favourite tea?"))
    assert "error" in json.loads(mgr.handle_tool_call("recallic_delete", {"memory_id": "not-a-number"}))
    mgr.shutdown_all()


def test_shutdown_finishes_queued_stores(home):
    user = _user()
    mgr, _ = _agent(home, user)
    _turn(mgr, 1, "My dog is called Biscuit.")
    mgr.shutdown_all()                                       # no flush first: shutdown must still write it

    mgr, _ = _agent(home, user)
    assert "Biscuit" in _turn(mgr, 1, "What is my dog called?")
    mgr.shutdown_all()


def test_cron_runs_read_but_do_not_write(home):
    user = _user()
    mgr, provider = _agent(home, user, agent_context="cron")
    _turn(mgr, 1, "My locker code is 4417.")
    _done(mgr, provider)
    assert "error" in json.loads(mgr.handle_tool_call("recallic_add", {"content": "My bike is red."}))
    mgr.shutdown_all()

    mgr, _ = _agent(home, user)
    assert DECLINE in _turn(mgr, 1, "What is my locker code?")
    mgr.shutdown_all()


def test_config_prompt_and_availability(home, monkeypatch):
    mgr, provider = _agent(home, _user())
    assert "Recallic Memory" in mgr.build_system_prompt()
    assert {f["key"] for f in provider.get_config_schema()} >= {"api_key", "base_url", "user_id", "agent_id"}

    provider.save_config({"agent_id": "hermes-test", "api_key": "must-not-be-written"}, str(home))
    saved = json.loads((home / "recallic.json").read_text())
    assert saved["agent_id"] == "hermes-test" and saved["prefetch_wait_secs"] == 7.5 and "api_key" not in saved
    mgr.shutdown_all()

    monkeypatch.delenv("RECALLIC_API_KEY")                  # no key: Hermes runs without the provider, with a hint
    assert resolve_memory_provider("recallic") is None
    from plugins.memory import load_memory_provider
    assert "RECALLIC_API_KEY" in load_memory_provider("recallic").unavailable_reason()
