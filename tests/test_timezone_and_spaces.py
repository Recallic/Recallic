"""Dates in the deployment's time zone (time.zone / RECALLIC_TIMEZONE) and Recallic Spaces in the Python SDK and the
MCP server (dogfooding findings, 6 Dec 2026)."""
import calendar
import sys
from datetime import datetime, timezone

import pytest

from backend import settings
from tests.conftest import ROOT
from tests.test_clients import live_server  # noqa: F401 (fixture)

sys.path.insert(0, str(ROOT / "sdk" / "python"))
from recallic import Memory  # noqa: E402
from recallic import context as ctx  # noqa: E402
from recallic.client import RecallicError  # noqa: E402
from recallic.mcp_server import TOOLS, RecallicMCP  # noqa: E402

# 03:30 on 6 Dec 2026 in Kolkata is still 5 Dec in UTC
LATE_NIGHT_IST = calendar.timegm((2026, 12, 5, 22, 0, 0))


@pytest.fixture
def ist(monkeypatch):
    monkeypatch.setenv("RECALLIC_TIMEZONE", "Asia/Kolkata")
    yield
    monkeypatch.delenv("RECALLIC_TIMEZONE")


# ------------------------------------------------------------------ server: time zone

def test_default_zone_is_utc(monkeypatch):
    monkeypatch.delenv("RECALLIC_TIMEZONE", raising=False)
    assert settings.tz_name() == "UTC" and settings.tz() == timezone.utc


def test_unknown_zone_falls_back_to_utc(monkeypatch):
    monkeypatch.setenv("RECALLIC_TIMEZONE", "Mars/Olympus_Mons")
    assert settings.tz_name() == "UTC" and settings.tz() == timezone.utc


def test_relative_dates_use_the_day_where_it_was_said(monkeypatch, ist):
    from backend.brain.features.dates import annotate, resolve
    text = "I moved to Pune yesterday"
    assert annotate(text, resolve(text, LATE_NIGHT_IST)) == "I moved to Pune yesterday [5 December 2026]"
    monkeypatch.setenv("RECALLIC_TIMEZONE", "UTC")
    assert annotate(text, resolve(text, LATE_NIGHT_IST)) == "I moved to Pune yesterday [4 December 2026]"


def test_since_month_and_period_ends_follow_the_zone(monkeypatch, ist):
    from backend.brain.features import as_of
    # said at 01:00 on 1 March 2026 in Kolkata (28 Feb in UTC): "since March" is this March, not last year's
    said = calendar.timegm((2026, 2, 28, 19, 30, 0))
    start_ist = as_of.effective_time({"timestamp": said, "content": "Since March I've been living in Lisbon"})
    assert datetime.fromtimestamp(start_ist, settings.tz()).date().isoformat() == "2026-03-01"
    end_ist = as_of._end_of_month(2025, 3)
    monkeypatch.setenv("RECALLIC_TIMEZONE", "UTC")
    start_utc = as_of.effective_time({"timestamp": said, "content": "Since March I've been living in Lisbon"})
    assert datetime.fromtimestamp(start_utc, timezone.utc).date().isoformat() == "2025-03-01"
    assert as_of._end_of_month(2025, 3) - end_ist == 5.5 * 3600  # March ends 5 h 30 earlier in Kolkata


def test_recall_reports_its_zone(live_server, api_keys):  # noqa: F811
    mem = Memory(api_key=api_keys["alice"]["X-API-Key"], base_url=live_server)
    mem.store("My locker code is 4417")
    assert mem.recall("What is my locker code?")["timezone"] == "UTC"


# ------------------------------------------------------------------ SDK: dates shown in the server's zone

def test_sdk_shows_dates_in_the_zone_the_server_reports():
    assert ctx._when(LATE_NIGHT_IST) == "05 Dec 2026"  # older servers send no zone: UTC, as before
    assert ctx._when(LATE_NIGHT_IST, "Asia/Kolkata") == "06 Dec 2026"
    assert ctx._when(LATE_NIGHT_IST, "No/Such_Zone") == "05 Dec 2026"
    out = {"status": "CONSISTENT", "timezone": "Asia/Kolkata",
           "memories": [{"id": 1, "content": "The article publishes Monday", "timestamp": LATE_NIGHT_IST}]}
    assert "- [06 Dec 2026] The article publishes Monday" in ctx.format_context(out)
    assert "[2026-12-06]" in ctx._answer_prompt_memories(out, 10)


# ------------------------------------------------------------------ SDK: space / spaces

def test_sdk_sends_space_and_spaces_only_when_given():
    sent = []
    mem = Memory(api_key="rs_test", base_url="http://unused")
    mem.client.request = lambda method, path, data=None, params=None: sent.append((path, data)) or {"results": []}
    mem.store("The orders service uses PostgreSQL 16.", space="sp_eng")
    mem.store("No space here")
    mem.recall("Which database?", spaces="sp_eng")
    mem.recall("Which database?", spaces=["sp_eng", "sp_launch"])
    mem.recall("Which database?")
    assert sent[0][1]["space"] == "sp_eng" and "space" not in sent[1][1]
    assert sent[2][1]["spaces"] == ["sp_eng"] and sent[3][1]["spaces"] == ["sp_eng", "sp_launch"]
    assert "spaces" not in sent[4][1]


def test_sdk_sends_source_only_when_given():
    sent = []
    mem = Memory(api_key="rs_test", base_url="http://unused")
    mem.client.request = lambda method, path, data=None, params=None: sent.append((path, data)) or {"results": []}
    mem.store("Deploys are on Tuesdays", source="docs/runbook.md")
    mem.store("No source here")
    mem.store_many(["a", {"content": "b", "source": "PR #12"}], source="slack#eng")
    assert sent[0][1]["source"] == "docs/runbook.md" and "source" not in sent[1][1]
    assert [it["source"] for it in sent[2][1]["items"]] == ["slack#eng", "PR #12"]


class FakeSpacesMemory:
    ROWS = [{"id": "sp_eng", "name": "Engineering", "level": "write", "can_delete": False, "private": False},
            {"id": "sp_launch", "name": "Launch", "level": "manage", "can_delete": True, "private": False},
            {"id": "sp_board", "name": "Board", "level": "read", "can_delete": False, "private": False}]

    def __init__(self, spaces=True):
        self.calls, self.has_spaces = [], spaces

    def spaces(self):
        if not self.has_spaces:
            raise RecallicError(404, "Not Found")
        return self.ROWS

    def store(self, content, **kw):
        self.calls.append(("store", content, kw))
        return {"status": "stored", "memory_id": 7}

    def recall(self, query, **kw):
        self.calls.append(("recall", query, kw))
        return {"status": "CONSISTENT", "recall_id": "r1", "timezone": "Asia/Kolkata", "receipt": {"reason": "ok"},
                "memories": [{"id": 7, "space": "sp_eng", "content": "Deploys happen on Tuesdays",
                              "timestamp": LATE_NIGHT_IST, "relevance": 0.9}]}


def test_mcp_writes_to_the_default_space_or_the_one_named():
    mem = FakeSpacesMemory()
    mcp = RecallicMCP(mem, agent_id="claude-code", space="Engineering")
    assert mcp.call_tool("store_memory", {"content": "Deploys happen on Tuesdays"}) == "stored: memory 7 in Engineering"
    assert mem.calls[-1][2]["space"] == "sp_eng"
    assert mcp.call_tool("store_memory", {"content": "Launch is Monday", "space": "launch"}).endswith("in Launch")
    assert mem.calls[-1][2]["space"] == "sp_launch"
    with pytest.raises(ValueError, match="choose one of: Engineering, Launch"):
        mcp.call_tool("store_memory", {"content": "x", "space": "Board"})  # read-only for this key
    with pytest.raises(ValueError, match="no space 'Nope'"):
        mcp.call_tool("store_memory", {"content": "x", "space": "Nope"})


def test_mcp_recall_searches_every_space_or_the_named_ones_and_labels_them():
    mem = FakeSpacesMemory()
    mcp = RecallicMCP(mem, agent_id="claude-code", space="Engineering")
    text = mcp.call_tool("recall_memory", {"query": "When do deploys happen?"})
    assert "spaces" not in mem.calls[-1][2] and "user_id" not in mem.calls[-1][2]
    assert "- [memory 7] [Engineering] [06 Dec 2026] Deploys happen on Tuesdays" in text
    mcp.call_tool("recall_memory", {"query": "When do deploys happen?", "spaces": ["Board", "sp_launch"]})
    assert mem.calls[-1][2]["spaces"] == ["sp_board", "sp_launch"]  # reading a read-only space is fine


def test_mcp_tool_list_names_the_spaces():
    mcp = RecallicMCP(FakeSpacesMemory(), space="sp_eng")
    tools = {t["name"]: t for t in mcp.tools()}
    store = tools["store_memory"]["inputSchema"]["properties"]["space"]["description"]
    recall = tools["recall_memory"]["inputSchema"]["properties"]["spaces"]["description"]
    assert "write to: Engineering, Launch. Default here: Engineering." in store
    assert "read: Engineering, Launch, Board." in recall
    assert "Spaces you can" not in str(TOOLS)  # the shared list is not modified


def test_mcp_without_spaces_behaves_as_before():
    mem = FakeSpacesMemory(spaces=False)
    mcp = RecallicMCP(mem, agent_id="claude-desktop", user_id="alice")
    assert mcp.tools() is TOOLS
    assert mcp.call_tool("store_memory", {"content": "I live in Pune"}) == "stored: memory 7"
    assert mem.calls[-1][2] == {"agent_id": "claude-desktop", "memory_type": "shared", "user_id": "alice"}
    mcp.call_tool("recall_memory", {"query": "Where do I live?"})
    assert mem.calls[-1][2]["user_id"] == "alice"
    with pytest.raises(ValueError, match="no spaces"):
        mcp.call_tool("store_memory", {"content": "x", "space": "Engineering"})
