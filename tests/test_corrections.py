"""Corrections (backend/brain/memory/corrections.py) and the versions of the rules that read each message."""
import json
import sqlite3
import time

import pytest

THEN = 1_700_000_000.0
MONDAY, TUESDAY = "The launch review is on Monday.", "The launch review is on Tuesday."


def _store(client, h, content, **extra):
    r = client.post("/memory/store", json={"content": content, "timestamp": THEN, **extra}, headers=h)
    assert r.status_code == 200, r.text
    return r.json()["data"]["memory_id"]


def _edit(client, h, mid, content, **extra):
    r = client.put(f"/memory/{mid}", json={"content": content, **extra}, headers=h)
    assert r.status_code == 200, r.text
    return r.json()["data"]


def _get(client, h, path, **params):
    r = client.get(f"/memory/{path}", params=params, headers=h)
    assert r.status_code == 200, r.text
    return r.json()["data"]


def _mm():
    from backend.api.deps import get_memory_manager
    return get_memory_manager()


def _everywhere(text):
    """Rows holding `text` in any table of the memory database, except full-text internals."""
    out = set()
    with sqlite3.connect(_mm().episodic.db_path) as c:
        for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE '%fts%' "
                              "AND name NOT LIKE '%vocab%'").fetchall():
            if any(text in str(v) for row in c.execute(f"SELECT * FROM {t}") for v in row):
                out.add(t)
    return out


def test_a_corrected_statement_is_kept_as_withdrawn_and_never_answers(client, api_keys):
    h = api_keys["alice"]
    mid = _store(client, h, MONDAY)
    before = time.time()
    out = _edit(client, h, mid, TUESDAY, keep_previous=True, reason="misread the invite")
    assert out["status"] == "edited" and out["previous_kept"] is True
    receipt = out["receipt"]
    assert receipt["reason"] == "corrected" and receipt["all_copies_gone"] is False  # the receipt does not overclaim
    assert receipt["verified_absent"]["withdrawn_copy"] is False
    assert all(v for k, v in receipt["verified_absent"].items() if k != "withdrawn_copy")

    (w,) = _get(client, h, "corrections")
    assert w["content"] == MONDAY and w["memory_id"] == mid and w["replaced_by"] == out["memory_id"]
    assert w["reason"] == "misread the invite" and w["withdrawn_by"] and abs(w["said_at"] - THEN) < 1e-6
    assert w["recorded_at"] <= before <= w["withdrawn_at"]

    rec = client.post("/memory/recall", json={"query": "When is the launch review?", "keep_on_decline": True},
                      headers=h).json()["data"]
    assert rec["memories"] and "Monday" not in json.dumps(rec)  # nowhere in the result, the receipt included
    got = rec["memories"][0]["receipt"]
    assert [c["memory_id"] for c in got["corrected"]] == [mid] and got["recorded_at"] >= before


def test_a_plain_edit_still_leaves_nothing_of_the_old_text(client, api_keys):
    h = api_keys["alice"]
    out = _edit(client, h, _store(client, h, MONDAY), TUESDAY)
    assert out["previous_kept"] is False and out["receipt"]["all_copies_gone"]
    assert _get(client, h, "corrections") == [] and _everywhere("Monday") == set()


def test_what_was_believed_at_a_past_moment(client, api_keys):
    h = api_keys["alice"]
    mid = _store(client, h, MONDAY)
    time.sleep(0.02)
    then = time.time()
    time.sleep(0.02)
    new = _edit(client, h, mid, TUESDAY, keep_previous=True)["memory_id"]
    old_view, now_view = _get(client, h, "known", at=then), _get(client, h, "known", at=time.time())
    assert [(m["memory_id"], m["content"], m["replaced_by"]) for m in old_view["memories"]] == [(mid, MONDAY, new)]
    assert [(m["memory_id"], m["withdrawn_at"]) for m in now_view["memories"]] == [(new, None)]
    assert _get(client, h, "known", at=THEN)["memories"] == []  # said then, but not yet recorded


def test_memories_from_before_the_column_are_unknown_not_guessed(client, api_keys):
    h = api_keys["alice"]
    _store(client, h, MONDAY)
    with sqlite3.connect(_mm().episodic.db_path) as c:
        c.execute("UPDATE episodic_events SET recorded_at = NULL")
    out = _get(client, h, "known", at=time.time())
    assert out["memories"] == [] and out["unknown_recorded_time"] == 1


def test_an_old_database_gets_the_column(tmp_path):
    from backend.brain.memory.corrections import Corrections
    from backend.brain.memory.episodic.episodic_memory import EpisodicMemory
    path = str(tmp_path / "old.db")
    EpisodicMemory(path)
    with sqlite3.connect(path) as c:
        c.execute("ALTER TABLE episodic_events DROP COLUMN recorded_at")
        c.execute("INSERT INTO episodic_events (user_id, agent_id, memory_type, content, timestamp) "
                  "VALUES ('u', 'a', 'private', 'old', 5)")
    EpisodicMemory(path)
    assert Corrections(path).known("u", time.time()) == {"at": pytest.approx(time.time(), abs=5), "memories": [],
                                                         "unknown_recorded_time": 1}


def test_a_chain_is_kept_and_deleting_the_memory_deletes_all_of_it(client, api_keys):
    h = api_keys["alice"]
    a = _store(client, h, MONDAY)
    b = _edit(client, h, a, TUESDAY, keep_previous=True)["memory_id"]
    c = _edit(client, h, b, "The launch review is on Friday.", keep_previous=True)["memory_id"]
    assert [w["memory_id"] for w in _get(client, h, "corrections", memory_id=c)] == [b, a]
    d = _edit(client, h, c, "The launch review is on Sunday.")["memory_id"]  # a plain edit keeps the link
    assert [w["memory_id"] for w in _get(client, h, "corrections", memory_id=d)] == [b, a]
    receipt = client.delete(f"/memory/{d}", headers=h).json()["data"]["receipt"]
    assert receipt["removed"]["withdrawn_versions"] == 2 and receipt["all_copies_gone"]
    assert _everywhere("launch review") == set()


def test_a_deleted_message_leaves_the_recent_messages_too(engine):
    mm = _mm()
    mid = mm.store("carol", MONDAY)["memory_id"]
    mm.store("carol", "I like tea.")
    receipt = mm.delete("carol", mid)
    assert receipt["removed"]["recent_messages"] == 2 and receipt["all_copies_gone"]
    assert mm.working.get("carol")["history"] == ["I like tea."]
    assert [m["content"] for m in mm.sensory.get("carol")] == ["I like tea."]


def test_one_withdrawn_version_can_be_deleted(client, api_keys):
    h = api_keys["alice"]
    a = _store(client, h, MONDAY)
    b = _edit(client, h, a, TUESDAY, keep_previous=True)["memory_id"]
    c = _edit(client, h, b, "The launch review is on Friday.", keep_previous=True)["memory_id"]
    receipt = client.delete(f"/memory/{b}", headers=h).json()["data"]["receipt"]
    assert receipt["all_copies_gone"] and [w["memory_id"] for w in _get(client, h, "corrections", memory_id=c)] == [a]
    assert _mm().audit.verify()[0]


def test_other_users_see_and_delete_nothing(client, api_keys):
    a = _store(client, api_keys["alice"], MONDAY)
    _edit(client, api_keys["alice"], a, TUESDAY, keep_previous=True)
    bob = api_keys["bob"]
    assert _get(client, bob, "corrections") == [] and _get(client, bob, "corrections", memory_id=a + 1) == []
    assert _get(client, bob, "known", at=time.time())["memories"] == []
    for path in ("corrections", "known"):
        assert client.get(f"/memory/{path}", params={"user_id": "alice", "at": 1}, headers=bob).status_code == 403
    assert client.delete(f"/memory/{a}", headers=bob).status_code == 404
    assert len(_get(client, api_keys["alice"], "corrections")) == 1


def test_clearing_a_user_clears_the_withdrawn(engine):
    mm = _mm()
    for u in ("carol", "dan"):
        mm.edit(u, mm.store(u, MONDAY)["memory_id"], TUESDAY, keep_previous=True)
    mm.clear_user("carol")
    assert mm.corrections.history("carol") == [] and len(mm.corrections.history("dan")) == 1
    mm.clear_all()
    assert mm.corrections.history("dan") == []


def test_a_failed_correction_restores_the_memory_and_its_history(engine, monkeypatch):
    mm = _mm()
    a = mm.store("carol", MONDAY, timestamp=THEN)["memory_id"]
    b = mm.edit("carol", a, TUESDAY, keep_previous=True)["memory_id"]
    real = mm.store

    def broken(user_id, message, **kw):
        if message == "new text":
            raise RuntimeError("disk full")
        return real(user_id, message, **kw)
    monkeypatch.setattr(mm, "store", broken)
    with pytest.raises(RuntimeError):
        mm.edit("carol", b, "new text", keep_previous=True)
    (live,) = mm.corrections.known("carol", time.time())["memories"]
    assert live["content"] == TUESDAY
    assert [w["memory_id"] for w in mm.corrections.history("carol", live["memory_id"])] == [a]
    assert len(mm.corrections.history("carol")) == 1


def test_merged_and_unchanged(client, api_keys):
    h = api_keys["alice"]
    a, b = _store(client, h, MONDAY), _store(client, h, TUESDAY)
    assert _edit(client, h, a, MONDAY, keep_previous=True)["previous_kept"] is False
    assert _get(client, h, "corrections") == []
    out = _edit(client, h, a, TUESDAY, keep_previous=True)
    assert out["status"] == "merged" and out["memory_id"] == b
    assert [w["memory_id"] for w in _get(client, h, "corrections", memory_id=b)] == [a]


def test_refusals(client, api_keys):
    h = api_keys["alice"]
    mid = _store(client, h, MONDAY)
    assert client.put(f"/memory/{mid}", json={"content": TUESDAY, "reason": "x"}, headers=h).status_code == 422
    d = client.post("/memory/decision", json={"subject": "queue", "choice": "SQS"}, headers=h).json()["data"]["memory_id"]
    assert client.put(f"/memory/{d}", json={"content": "x", "keep_previous": True}, headers=h).status_code == 422
    assert d in [m["memory_id"] for m in _get(client, h, "known", at=time.time())["memories"]]  # refused, not lost


def test_export_includes_the_withdrawn(client, api_keys):
    h = api_keys["alice"]
    _edit(client, h, _store(client, h, MONDAY), TUESDAY, keep_previous=True)
    out = _get(client, h, "export")
    assert [m["content"] for m in out["memories"]] == [TUESDAY] and [w["content"] for w in out["withdrawn"]] == [MONDAY]


def test_every_message_says_which_rules_read_it_also_without_facts(client, api_keys):
    from backend.brain.features.facts import EXTRACTOR_VERSION
    h = api_keys["alice"]
    _store(client, h, "what a lovely evening, honestly")
    (m,) = _get(client, h, "export")["memories"]
    assert m["derived"]["facts"] == [] and m["derived"]["derived_by"]["extractor"] == EXTRACTOR_VERSION


def test_the_replacement_version_follows_the_code_and_the_settings(client, api_keys, monkeypatch):
    from backend import settings
    from backend.brain.features import rules_version
    h = api_keys["alice"]
    _store(client, h, MONDAY)
    rec = client.post("/memory/recall", json={"query": "When is the launch review?", "keep_on_decline": True}, headers=h)
    now = rec.json()["data"]["receipt"]["versions"]["replacement"]
    assert now == rules_version.replacement_version()
    real = settings.get
    monkeypatch.setattr(settings, "get", lambda k, d=None: {"enabled": False} if k == "recall.supersede" else real(k, d))
    changed = rules_version.replacement_version()
    monkeypatch.setattr(settings, "get", real)
    monkeypatch.setattr(rules_version, "_code", lambda: b"other rules")
    assert len({now, changed, rules_version.replacement_version()}) == 3
