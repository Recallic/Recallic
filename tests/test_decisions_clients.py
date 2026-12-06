"""Decision memory through the clients: Python SDK decide/decisions/why, the MCP tools record_decision and why, and
the TypeScript SDK (skipped without Node or a built sdk/typescript), all against a live server."""
import json
import shutil
import subprocess
import sys

import pytest

from tests.conftest import ROOT
from tests.test_clients import live_server  # noqa: F401 (fixture)

sys.path.insert(0, str(ROOT / "sdk" / "python"))
from recallic import Memory, RecallicError  # noqa: E402
from recallic.mcp_server import TOOLS, RecallicMCP  # noqa: E402

DIST = ROOT / "sdk" / "typescript" / "dist" / "index.js"


def _mem(live_server, api_keys, who="alice"):  # noqa: F811
    return Memory(api_key=api_keys[who]["X-API-Key"], base_url=live_server)


def test_python_sdk_decide_replace_list_and_why(live_server, api_keys):  # noqa: F811
    mem = _mem(live_server, api_keys)
    a = mem.decide("orders database", "MySQL", reasons=["the team knows it"], timestamp=1_700_000_000)
    b = mem.decide("Orders database", "PostgreSQL 16", reasons=["JSON columns"], alternatives=["MySQL"],
                   sources=["ADR-12"])
    assert a["status"] == "stored" and a["current"] is True and a["replaces"] is None
    assert b["current"] is True and b["replaces"] == a["memory_id"]

    groups = mem.decisions()
    assert len(groups) == 1 and groups[0]["user_id"] == "alice"
    assert [d["choice"] for d in groups[0]["history"]] == ["MySQL", "PostgreSQL 16"]
    assert groups[0]["current"]["sources"] == ["ADR-12"] and groups[0]["current"]["decided_by"] == {"id": "default_agent"}
    assert groups[0]["history"][0]["replaced_by"] == b["memory_id"]
    assert mem.decisions(subject="the orders database")[0]["current"]["memory_id"] == b["memory_id"]
    assert mem.decisions(subject="payments queue") == []

    out = mem.why("Why did we pick PostgreSQL?")
    assert out["intent"] == "decision" and out["decision"]["current"]["choice"] == "PostgreSQL 16"
    assert "JSON columns" in out["answer"]["text"]
    assert mem.why("Where does Bob live?").get("intent") != "decision"  # no decision: ordinary recall

    with pytest.raises(RecallicError) as e:
        mem.decide("orders database", "")
    assert e.value.status == 422


def test_python_sdk_decisions_respect_owner_and_agent(live_server, api_keys):  # noqa: F811
    alice = _mem(live_server, api_keys)
    alice.decide("CI", "GitHub Actions", agent_id="planner")  # private to "planner"
    assert alice.decisions() == []
    assert alice.decisions(agent_id="planner")[0]["current"]["choice"] == "GitHub Actions"
    assert _mem(live_server, api_keys, "bob").decisions() == []


def test_mcp_record_decision_and_why(live_server, api_keys):  # noqa: F811
    mcp = RecallicMCP(_mem(live_server, api_keys), agent_id="claude-code")
    names = [t["name"] for t in mcp.tools()]
    assert "record_decision" in names and "why" in names
    first = mcp.call_tool("record_decision", {"subject": "issue tracker", "choice": "Jira"})
    assert first.startswith("stored: decision on issue tracker = Jira") and "replaces" not in first
    second = mcp.call_tool("record_decision", {"subject": "issue tracker", "choice": "Linear",
                                               "reasons": ["faster"], "alternatives": ["Jira"],
                                               "sources": ["retro 4 Dec"]})
    assert "replaces the earlier decision" in second

    text = mcp.call_tool("why", {"question": "Why did we pick Linear?"})
    assert text.startswith("answer: ") and "faster" in text.splitlines()[0]
    hist = [line for line in text.splitlines() if line.startswith("- [memory")]
    assert len(hist) == 2 and "Jira (replaced by memory" in hist[0] and "recorded by claude-code" in hist[0]
    assert "Linear (CURRENT; recorded by claude-code" in hist[1]
    assert "why: faster" in hist[1] and "considered instead: Jira" in hist[1] and "sources: retro 4 Dec" in hist[1]

    other = mcp.call_tool("why", {"question": "Why did we pick Kafka?"})
    assert other.startswith("no recorded decision matches; ordinary recall:\nstatus: ")


def test_mcp_record_decision_goes_to_the_space():
    class FakeSpaces:
        def __init__(self):
            self.calls = []

        def spaces(self):
            return [{"id": "sp_eng", "name": "Engineering", "level": "write"},
                    {"id": "sp_all", "name": "Company", "level": "read"}]

        def decide(self, subject, choice, **kw):
            self.calls.append((subject, choice, kw))
            return {"status": "stored", "memory_id": 7, "subject": subject, "current": True, "replaces": None}

    mem = FakeSpaces()
    mcp = RecallicMCP(mem, agent_id="claude-code", space="Engineering")
    assert mcp.call_tool("record_decision", {"subject": "CI", "choice": "Buildkite"}).endswith("in Engineering")
    assert mem.calls[0][2]["space"] == "sp_eng" and "user_id" not in mem.calls[0][2]
    with pytest.raises(ValueError, match="no space 'Company' you can write to"):
        mcp.call_tool("record_decision", {"subject": "CI", "choice": "Buildkite", "space": "Company"})
    space_desc = next(t for t in mcp.tools() if t["name"] == "record_decision")["inputSchema"]["properties"]["space"]
    assert "Spaces you can write to: Engineering." in space_desc["description"]


def test_mcp_tool_schemas_are_complete():
    for name in ("record_decision", "why"):
        t = next(t for t in TOOLS if t["name"] == name)
        assert t["description"] and t["annotations"]["title"]
        assert set(t["inputSchema"]["required"]) <= set(t["inputSchema"]["properties"])


TS = r"""
const { Memory } = require(process.argv[1]);
(async () => {
  const mem = new Memory({ apiKey: process.argv[2], baseUrl: process.argv[3] });
  const a = await mem.decide("deploy day", "Tuesday", { reasons: ["QA is in on Tuesdays"] });
  const b = await mem.decide("deploy day", "Wednesday", { alternatives: ["Tuesday"] });
  const groups = await mem.decisions();
  const one = await mem.decisions({ subject: "Deploy day" });
  const why = await mem.why("Why did we choose Tuesday?");
  console.log(JSON.stringify({ a, b, groups, one, why }));
})().catch((e) => { console.error(e); process.exit(1); });
"""


@pytest.mark.skipif(not shutil.which("node") or not DIST.exists(),
                    reason="needs node and a built sdk/typescript (npm run build)")
def test_ts_sdk_decide_decisions_and_why(live_server, api_keys):  # noqa: F811
    res = subprocess.run(["node", "-e", TS, str(DIST), api_keys["alice"]["X-API-Key"], live_server],
                         capture_output=True, text=True, timeout=60)
    assert res.returncode == 0, res.stderr
    r = json.loads(res.stdout)
    assert r["b"]["replaces"] == r["a"]["memory_id"] and r["b"]["current"] is True
    assert [d["choice"] for d in r["groups"][0]["history"]] == ["Tuesday", "Wednesday"]
    assert r["one"][0]["current"]["memory_id"] == r["b"]["memory_id"]
    assert r["why"]["intent"] == "decision" and "replaced" in r["why"]["answer"]["text"]
