"""Decision memory (features/decisions.py, POST /memory/decision, GET /memory/decisions): store, replace, history."""
from backend.brain.features import decisions

DAY = 86400.0
T0 = 1_760_000_000.0


def _decide(client, h, subject, choice, ts=None, **extra):
    body = {"subject": subject, "choice": choice, **extra}
    if ts is not None:
        body["timestamp"] = ts
    r = client.post("/memory/decision", json=body, headers=h)
    assert r.status_code == 200, r.text
    return r.json()["data"]


def _groups(client, h, **params):
    r = client.get("/memory/decisions", params=params, headers=h)
    assert r.status_code == 200, r.text
    return r.json()["data"]


# ---------------------------------------------------------------- unit

def test_subject_key_ignores_case_punctuation_and_articles():
    assert decisions.subject_key("The Orders-DB") == decisions.subject_key("orders db") == "orders db"
    assert decisions.subject_key("  Our   Café ") == "cafe"
    assert decisions.subject_key("the") == ""


def test_normalise_needs_subject_and_choice_and_cleans_lists():
    assert decisions.normalise({"subject": "db"}) is None
    assert decisions.normalise({"choice": "x"}) is None
    d = decisions.normalise({"subject": " Orders  DB ", "choice": "PostgreSQL 16", "reasons": ["a", "a", " b ", 3, ""],
                             "evil": "dropped"})
    assert d == {"subject": "Orders DB", "subject_key": "orders db", "choice": "PostgreSQL 16",
                 "reasons": ["a", "b"], "alternatives": [], "sources": []}


def test_render_is_one_searchable_paragraph():
    d = decisions.normalise({"subject": "orders database", "choice": "PostgreSQL 16", "reasons": ["JSON columns."],
                             "alternatives": ["MySQL", "DynamoDB"], "sources": ["PR #412"]})
    assert decisions.render(d) == ("Decision on orders database: PostgreSQL 16. Why: JSON columns. "
                                   "Considered instead: MySQL, DynamoDB. Sources: PR #412.")


# ---------------------------------------------------------------- API

def test_record_then_replace_keeps_history(client, api_keys):
    h = api_keys["alice"]
    a = _decide(client, h, "Orders database", "MySQL", ts=T0, reasons=["the team knows it"], sources=["ENG-1"])
    assert a["status"] == "stored" and a["current"] and a["replaces"] is None and a["subject"] == "Orders database"
    b = _decide(client, h, "the Orders  Database", "PostgreSQL 16", ts=T0 + DAY, reasons=["JSON columns"],
                alternatives=["MySQL"], sources=["PR #412"])
    assert b["current"] and b["replaces"] == a["memory_id"]

    [g] = _groups(client, h)
    assert g["subject_key"] == "orders database" and g["user_id"] == "alice"
    assert g["current"]["choice"] == "PostgreSQL 16" and g["current"]["replaced_by"] is None
    assert [d["choice"] for d in g["history"]] == ["MySQL", "PostgreSQL 16"]
    assert g["history"][0]["replaced_by"] == b["memory_id"]
    assert g["current"]["reasons"] == ["JSON columns"] and g["current"]["sources"] == ["PR #412"]
    assert g["current"]["decided_by"] == {"id": "default_agent"} and abs(g["current"]["decided_at"] - T0 - DAY) < 1
    assert _groups(client, h, subject="ORDERS database")[0]["history"] == g["history"]
    assert _groups(client, h, subject="payments") == []


def test_going_back_to_an_earlier_choice_is_a_new_decision(client, api_keys):
    h = api_keys["alice"]
    first = _decide(client, h, "cache", "Redis", ts=T0)
    _decide(client, h, "cache", "Memcached", ts=T0 + DAY)
    again = _decide(client, h, "cache", "Redis", ts=T0 + 2 * DAY)  # same text as the first: not a duplicate
    assert again["status"] == "stored" and again["memory_id"] != first["memory_id"] and again["current"]
    [g] = _groups(client, h, subject="cache")
    assert [d["choice"] for d in g["history"]] == ["Redis", "Memcached", "Redis"]


def test_an_older_decision_recorded_later_goes_into_the_history(client, api_keys):
    h = api_keys["alice"]
    new = _decide(client, h, "frontend framework", "React", ts=T0 + 10 * DAY)
    old = _decide(client, h, "frontend framework", "Vue", ts=T0)  # recorded after, made before
    assert not old["current"] and old["replaces"] is None
    [g] = _groups(client, h)
    assert g["current"]["memory_id"] == new["memory_id"]
    assert [d["choice"] for d in g["history"]] == ["Vue", "React"]


def test_subjects_are_separate_and_latest_first(client, api_keys):
    h = api_keys["alice"]
    _decide(client, h, "deploy target", "Fly.io", ts=T0)
    _decide(client, h, "queue", "SQS", ts=T0 + DAY)
    assert [g["subject"] for g in _groups(client, h)] == ["queue", "deploy target"]


def test_invalid_decisions_are_refused(client, api_keys):
    h = api_keys["alice"]
    for body in ({"subject": "db"}, {"choice": "x"}, {"subject": "!!!", "choice": "x"},
                 {"subject": "db", "choice": "x", "reasons": ["r"] * 21}):
        assert client.post("/memory/decision", json=body, headers=h).status_code == 422, body
    assert client.get("/memory/decisions", params={"spaces": ["a\x01"]}, headers=h).status_code == 422


def test_decisions_are_private_to_their_owner(client, api_keys):
    _decide(client, api_keys["alice"], "orders database", "PostgreSQL")
    assert _groups(client, api_keys["bob"]) == []
    assert client.get("/memory/decisions", params={"user_id": "alice"}, headers=api_keys["bob"]).status_code == 403
    assert client.post("/memory/decision", json={"subject": "s", "choice": "c", "user_id": "alice"},
                       headers=api_keys["bob"]).status_code == 403


def test_private_decisions_follow_agent_visibility(client, api_keys):
    h = api_keys["alice"]
    _decide(client, h, "linter", "ruff", agent_id="coder")
    assert _groups(client, h) == []                      # default_agent cannot see coder's private memory
    assert _groups(client, h, agent_id="coder")[0]["current"]["choice"] == "ruff"
    _decide(client, h, "formatter", "black", agent_id="coder", memory_type="shared")
    assert [g["subject"] for g in _groups(client, h)] == ["formatter"]


def test_ordinary_recall_finds_a_decision(client, api_keys):
    h = api_keys["alice"]
    _decide(client, h, "orders database", "PostgreSQL 16", reasons=["JSON columns"])
    rec = client.post("/memory/recall", json={"query": "orders database PostgreSQL", "keep_on_decline": True},
                      headers=h).json()["data"]
    assert any(m["content"].startswith("Decision on orders database: PostgreSQL 16.") for m in rec["memories"])


def test_edit_and_delete_keep_decisions_consistent(client, api_keys):
    h = api_keys["alice"]
    a = _decide(client, h, "orders database", "MySQL", ts=T0)
    b = _decide(client, h, "orders database", "PostgreSQL", ts=T0 + DAY)
    # editing the text of a decision memory keeps it a decision on the same subject (its metadata carries over)
    r = client.put(f"/memory/{a['memory_id']}", json={"content": "Decision on orders database: MySQL 8."}, headers=h)
    assert r.status_code == 200, r.text
    [g] = _groups(client, h)
    assert len(g["history"]) == 2 and g["current"]["memory_id"] == b["memory_id"]
    # deleting the current decision makes the earlier one current again
    assert client.delete(f"/memory/{b['memory_id']}", headers=h).status_code == 200
    [g] = _groups(client, h)
    assert g["current"]["choice"] == "MySQL" and len(g["history"]) == 1
