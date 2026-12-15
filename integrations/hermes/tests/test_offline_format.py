"""Offline tests of the context the model sees (no server). Without Hermes Agent installed, its modules are stubbed;
this file sorts after test_hermes_recallic.py so the stubs cannot make that file's importorskip pass."""
import importlib.util
import json
import sys
import types
from pathlib import Path

import pytest

PLUGIN_DIR = Path(__file__).resolve().parents[1]


_STUBS = {
    "agent": {}, "agent.memory_provider": {"MemoryProvider": object, "RecallStatus": object,
                                           "spawn_context_thread": None},
    "agent.secret_scope": {"get_secret": lambda key, default="": default},
    "tools": {}, "tools.registry": {"tool_error": lambda msg: json.dumps({"error": msg})},
    "utils": {"atomic_json_write": None, "read_json_or_empty": lambda path: {}},
}
try:  # with Hermes Agent's Python the real modules are used; otherwise stubs (pytest itself imports the plugin
    import agent.memory_provider  # noqa: F401  package, as the plugin directory has an __init__.py)
except ImportError:
    for _name, _attrs in _STUBS.items():
        sys.modules.setdefault(_name, types.SimpleNamespace(**_attrs))


@pytest.fixture(scope="module")
def plugin():
    spec = importlib.util.spec_from_file_location("hermes_recallic_under_test", PLUGIN_DIR / "__init__.py",
                                                  submodule_search_locations=[str(PLUGIN_DIR)])
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # for its `from .local import ...`
    spec.loader.exec_module(module)
    return module


MEMS = [{"id": 1, "content": "I moved to Pune in March.", "timestamp": 1741000000}]


def test_answered_recall_lists_dated_memories(plugin):
    text = plugin.format_memories({"status": "CONSISTENT", "memories": MEMS})
    assert text.splitlines()[:3] == plugin.HEADER.splitlines() + [plugin.VALIDITY]
    assert "- [03 Mar 2025] I moved to Pune in March." in text
    assert plugin.NOT_SURE not in text and plugin.DECLINE_NOTE not in text


def test_declined_recall_with_memories_keeps_them_with_a_not_sure_note(plugin):
    for status in ("ABSTAINED", "NO_MATCH"):
        text = plugin.format_memories({"status": status, "memories": MEMS})
        assert "I moved to Pune in March." in text and text.endswith(plugin.NOT_SURE)
        assert plugin.DECLINE_NOTE not in text


def test_declined_recall_without_memories_gives_the_old_note(plugin):
    assert plugin.format_memories({"status": "ABSTAINED", "memories": []}) == plugin.DECLINE_NOTE
    assert plugin.format_memories({"status": "NO_MATCH"}, tell_model_on_decline=False) == ""


class _Client:
    def __init__(self, out):
        self.out, self.kwargs = out, None

    def recall(self, query, **kwargs):
        self.kwargs = kwargs
        return self.out


def test_search_tool_passes_keep_on_decline_and_flags_a_decline(plugin):
    client = _Client({"status": "ABSTAINED", "memories": MEMS})
    provider = plugin.RecallicMemoryProvider(client)
    found = json.loads(provider._tool_search({"query": "Where do I live?"}))
    assert client.kwargs["keep_on_decline"] is True
    assert found["count"] == 1 and found["status"] == "ABSTAINED" and plugin.NOT_SURE in found["note"]

    provider._keep_on_decline = False
    client.out = {"status": "ABSTAINED", "memories": []}
    found = json.loads(provider._tool_search({"query": "Where do I live?"}))
    assert client.kwargs["keep_on_decline"] is False and found["result"] == plugin.NO_RECORD
