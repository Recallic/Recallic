"""MCP local mode (RECALLIC_LOCAL_DIR): only the four tools LocalMemory can serve, the others refused, the engine's own
prints kept off stdout (the protocol channel), and engines before 0.1.6 (no keep_on_decline) still answer.
A stand-in LocalMemory keeps the test free of models."""
import io
import json
import sys

from tests.conftest import ROOT

sys.path.insert(0, str(ROOT / "sdk" / "python"))
import recallic.mcp_server as ms  # noqa: E402


class _Old:
    """LocalMemory as recallic-engine 0.1.5 had it: recall without keep_on_decline."""

    def __init__(self):
        self.stored = []

    def recall(self, query, user_id=None, agent_id=None, limit=10, mode=None, deep=None):
        print("engine noise that must not reach the protocol channel")
        return {"status": "CONSISTENT", "memories": [{"id": "1", "content": self.stored[-1], "timestamp": 1_700_000_000}]}

    def store(self, content, agent_id=None, memory_type="private"):
        self.stored.append(content)
        return {"status": "stored", "memory_id": str(len(self.stored))}

    def delete(self, memory_id):
        return {"deleted": memory_id}

    def export(self):
        return {"memories": [{"content": c} for c in self.stored]}


def _fake_local(monkeypatch):
    def init(self, path, agent_id):
        self.m = _Old()
    monkeypatch.setattr(ms._Local, "__init__", init)


def test_local_mode_lists_four_tools_and_refuses_the_rest(monkeypatch):
    _fake_local(monkeypatch)
    mcp = ms.RecallicMCP(ms._Local("x", "mcp"), "mcp", local=True)
    assert [t["name"] for t in mcp.tools()] == list(ms.LOCAL_TOOLS)
    out = mcp.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                      "params": {"name": "record_decision", "arguments": {"subject": "db", "choice": "pg"}}})
    assert "error" in out or out["result"]["isError"]


def test_local_mode_serves_over_stdio_with_clean_stdout(monkeypatch, capsys):
    _fake_local(monkeypatch)
    lines = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
             {"jsonrpc": "2.0", "method": "notifications/initialized"},
             {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
              "params": {"name": "store_memory", "arguments": {"content": "Staging Postgres is on port 5433."}}},
             {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
              "params": {"name": "recall_memory", "arguments": {"query": "Which port is staging on?"}}}]
    monkeypatch.setenv("RECALLIC_LOCAL_DIR", "/nonexistent/recallic-test")
    monkeypatch.setattr(sys, "stdin", io.StringIO("".join(json.dumps(x) + "\n" for x in lines)))
    real_stdout = sys.stdout
    try:
        assert ms.main([]) == 0
    finally:
        sys.stdout = real_stdout
    out, err = capsys.readouterr()
    replies = [json.loads(x) for x in out.splitlines()]  # every stdout line is JSON-RPC
    assert [r["id"] for r in replies] == [1, 2, 3]
    assert "record_decision" not in replies[0]["result"]["instructions"]
    assert "5433" in replies[2]["result"]["content"][0]["text"] and not replies[2]["result"]["isError"]
    assert "engine noise" in err and "ready" in err
