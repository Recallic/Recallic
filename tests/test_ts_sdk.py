"""TypeScript SDK (sdk/typescript, built to dist/): Recallic Spaces fields and dates in the server's time zone, run in
Node against a fake fetch and against a live server. Skipped when Node or the built SDK is missing."""
import json
import shutil
import subprocess

import pytest

from tests.conftest import ROOT
from tests.test_clients import live_server  # noqa: F401 (fixture)

DIST = ROOT / "sdk" / "typescript" / "dist" / "index.js"
pytestmark = pytest.mark.skipif(not shutil.which("node") or not DIST.exists(),
                                reason="needs node and a built sdk/typescript (npm run build)")

FAKE = r"""
const { Memory, formatContext, answerPromptMemories, day } = require(process.argv[1]);
const sent = [];
globalThis.fetch = async (url, init) => {
  sent.push({ path: new URL(url).pathname, body: init.body ? JSON.parse(init.body) : null });
  const data = url.endsWith("/org/whoami")
    ? { spaces: [{ id: "sp_eng", name: "Engineering", level: "write", can_delete: false, private: false }] }
    : { results: [] };
  return new Response(JSON.stringify({ status: "success", data }), { status: 200 });
};
(async () => {
  const mem = new Memory({ apiKey: "rs_test", baseUrl: "http://fake" });
  await mem.store("The orders service uses PostgreSQL 16.", { space: "sp_eng" });
  await mem.store("No space here");
  await mem.storeMany(["a", "b"], { space: "sp_eng" });
  await mem.recall("Which database?", { spaces: "sp_eng" });
  await mem.recall("Which database?", { spaces: ["sp_eng", "sp_launch"] });
  await mem.recall("Which database?");
  await mem.store("Deploys are on Tuesdays", { source: "docs/runbook.md" });
  await mem.storeMany(["a", { content: "b", source: "PR #12" }], { source: "slack#eng" });
  const spaces = await mem.spaces();
  const ts = Date.UTC(2026, 11, 5, 22, 0, 0) / 1000;  // 03:30 on 6 Dec 2026 in Kolkata, 5 Dec in UTC
  const out = { status: "CONSISTENT", timezone: "Asia/Kolkata", memories: [{ id: 1, content: "Publishes Monday", timestamp: ts }] };
  console.log(JSON.stringify({
    sent, spaces,
    days: [day(ts), day(ts, false, "Asia/Kolkata"), day(ts, true, "Asia/Kolkata"), day(ts, false, "No/Such_Zone"),
           day(ts, false, "UTC")],
    context: formatContext(out), prompt: answerPromptMemories(out),
  }));
})().catch((e) => { console.error(e); process.exit(1); });
"""

LIVE = r"""
const { Memory } = require(process.argv[1]);
(async () => {
  const mem = new Memory({ apiKey: process.argv[2], baseUrl: process.argv[3] });
  await mem.store("My bike lock code is 2290");
  const out = await mem.recall("What is my bike lock code?");
  console.log(JSON.stringify({ timezone: out.timezone, n: out.memories.length }));
})().catch((e) => { console.error(e); process.exit(1); });
"""


def _node(script, *args):
    res = subprocess.run(["node", "-e", script, str(DIST), *args], capture_output=True, text=True, timeout=60)
    assert res.returncode == 0, res.stderr
    return json.loads(res.stdout)


def test_ts_sdk_sends_space_and_spaces_and_shows_dates_in_the_servers_zone():
    r = _node(FAKE)
    bodies = [s["body"] for s in r["sent"]]
    assert bodies[0]["space"] == "sp_eng" and "space" not in bodies[1]
    assert r["sent"][2]["path"] == "/memory/store_batch" and bodies[2]["space"] == "sp_eng"
    assert bodies[3]["spaces"] == ["sp_eng"] and bodies[4]["spaces"] == ["sp_eng", "sp_launch"]
    assert "spaces" not in bodies[5]
    assert bodies[6]["source"] == "docs/runbook.md" and "source" not in bodies[1]
    assert [it["source"] for it in bodies[7]["items"]] == ["slack#eng", "PR #12"]
    assert r["sent"][8]["path"] == "/org/whoami" and r["spaces"][0]["name"] == "Engineering"
    assert r["days"] == ["05 Dec 2026", "06 Dec 2026", "2026-12-06", "05 Dec 2026", "05 Dec 2026"]
    assert "- [06 Dec 2026] Publishes Monday" in r["context"]
    assert "- [2026-12-06] Publishes Monday" in r["prompt"]


def test_ts_sdk_against_a_live_server(live_server, api_keys):  # noqa: F811
    r = _node(LIVE, api_keys["alice"]["X-API-Key"], live_server)
    assert r["timezone"] == "UTC" and r["n"] >= 1
