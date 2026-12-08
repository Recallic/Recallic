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


# ---------------------------------------------------------------- recall (step 2)

def _ask(client, h, q):
    r = client.post("/memory/recall", json={"query": q, "keep_on_decline": True}, headers=h)
    assert r.status_code == 200, r.text
    return r.json()["data"]


def _orders(client, h):
    a = _decide(client, h, "orders database", "MySQL", ts=T0, reasons=["the team knows it"])
    b = _decide(client, h, "orders database", "PostgreSQL 16", ts=T0 + 30 * DAY,
                reasons=["JSON columns", "better replication."], alternatives=["MySQL", "DynamoDB"], sources=["PR #412"])
    return a, b


def test_question_kinds():
    k = decisions.question_kind
    assert k("Why did we pick PostgreSQL?") == "why"
    assert k("What's the reasoning behind the cache choice?") == "why"
    assert k("Why PostgreSQL over DynamoDB?") == "over"
    assert k("What did we decide about the orders database?") == "what"
    assert k("Which queue did we go with?") == "what"
    assert k("Are we still on MySQL?") == "still"
    assert k("What did we use before PostgreSQL?") == "before"
    for q in ("Where does Asha live?", "Why is the sky blue?", "What did you have for lunch?", "Who is Meera?"):
        assert k(q) is None, q


def test_why_answers_from_the_current_decision(client, api_keys):
    h = api_keys["alice"]
    _, b = _orders(client, h)
    out = _ask(client, h, "Why did we pick PostgreSQL?")
    assert out["intent"] == "decision" and out["status"] == "CONSISTENT"
    assert out["answer"]["memory_id"] == b["memory_id"]
    assert "because: JSON columns; better replication" in out["answer"]["text"]
    assert out["memories"][0]["id"] == b["memory_id"] and len(out["memories"]) == 2  # the decision, then its history
    assert out["decision"]["subject"] == "orders database" and out["decision"]["user_id"] == "alice"
    assert out["decision"]["current"]["decided_by"] == {"id": "default_agent"}
    assert "recorded decision" in out["receipt"]["reason"]


def test_why_about_a_replaced_choice_says_it_was_replaced(client, api_keys):
    h = api_keys["alice"]
    a, _ = _orders(client, h)
    out = _ask(client, h, "Why did we choose MySQL?")
    assert out["answer"]["memory_id"] == a["memory_id"]
    assert "because: the team knows it" in out["answer"]["text"] and "replaced" in out["answer"]["text"]
    assert "PostgreSQL 16" in out["answer"]["text"]


def test_what_still_before_and_over(client, api_keys):
    h = api_keys["alice"]
    _orders(client, h)
    assert "is PostgreSQL 16" in _ask(client, h, "What did we decide about the orders database?")["answer"]["text"]
    assert _ask(client, h, "Are we still on MySQL?")["answer"]["text"].startswith("No.")
    assert _ask(client, h, "Are we still using PostgreSQL for orders?")["answer"]["text"].startswith("Yes.")
    before = _ask(client, h, "What did we use before PostgreSQL?")["answer"]["text"]
    assert before.startswith("Before PostgreSQL 16, the decision on orders database was MySQL")
    assert "among the alternatives" in _ask(client, h, "Why PostgreSQL over DynamoDB?")["answer"]["text"]
    assert "not recorded" in _ask(client, h, "Why PostgreSQL rather than Oracle?")["answer"]["text"]


def test_other_questions_use_ordinary_recall(client, api_keys):
    h = api_keys["alice"]
    _orders(client, h)
    client.post("/memory/store", json={"content": "I had pasta for lunch."}, headers=h)
    assert _ask(client, h, "What did I have for lunch?")["intent"] != "decision"
    # a decision-style question about something never decided falls through to ordinary recall
    assert _ask(client, h, "Why did we pick Kafka?")["intent"] != "decision"


def test_several_matching_decisions_are_all_named(client, api_keys):
    h = api_keys["alice"]
    _decide(client, h, "orders database", "PostgreSQL", ts=T0, reasons=["JSON"])
    _decide(client, h, "analytics database", "PostgreSQL", ts=T0 + DAY, reasons=["one engine to run"])
    out = _ask(client, h, "Why did we pick PostgreSQL?")
    assert out["answer"]["text"].startswith("2 recorded decisions match")
    assert "orders database" in out["answer"]["text"] and "analytics database" in out["answer"]["text"]


def test_decision_answers_respect_owners_and_the_setting(client, api_keys, monkeypatch):
    _orders(client, api_keys["alice"])
    assert _ask(client, api_keys["bob"], "Why did we pick PostgreSQL?")["intent"] != "decision"
    from backend import settings
    real = settings.get
    monkeypatch.setattr(settings, "get", lambda k, d=None: {"enabled": False} if k == "recall.decisions" else real(k, d))
    assert _ask(client, api_keys["alice"], "Why did we pick PostgreSQL?")["intent"] != "decision"


def test_a_replaced_choice_names_what_replaced_it_and_what_is_current(client, api_keys):
    h = api_keys["alice"]
    _decide(client, h, "cache", "Memcached", ts=T0, reasons=["simple"])
    _decide(client, h, "cache", "Redis", ts=T0 + DAY)
    _decide(client, h, "cache", "Valkey", ts=T0 + 2 * DAY)
    text = _ask(client, h, "Why did we pick Memcached?")["answer"]["text"]
    assert "replaced on" in text and "by Redis." in text and "The current decision is Valkey." in text


# ---------------------------------------------------------------- plain-text pick-up (step 3)

def test_from_text_picks_up_settled_team_decisions_only():
    got = decisions.from_text("We decided to use PostgreSQL for the orders service because we need transactions.")
    assert got is not None
    fields, rule = got
    assert fields["subject"] == "orders service" and fields["choice"] == "PostgreSQL"
    assert fields["reasons"] == ["we need transactions"] and rule == "verb_for"
    assert decisions.from_text("Logging stack decided: Loki + Grafana, replacing ELK.")[0]["alternatives"] == ["ELK"]
    for text in ("Should we use Postgres for orders?", "maybe we go with Redis for the cache",
                 "we decided not to add dark mode", "The board decided to raise prices next year.",
                 "If budget allows, we will go with Bedrock for the LLM.", "moved to Leeds for the new job",
                 "we'll decide on the logging stack next sprint", "I decided to take Friday off"):
        assert decisions.from_text(text) is None, text


def _from_text_on(monkeypatch):
    from backend import settings
    real = settings.get
    monkeypatch.setattr(settings, "get", lambda k, d=None: {"enabled": True, "from_text": True}
                        if k == "recall.decisions" else real(k, d))


def test_picked_up_decisions_are_off_by_default(client, api_keys):
    h = api_keys["alice"]
    client.post("/memory/store", json={"content": "We decided to use Redis for the cache."}, headers=h)
    assert _groups(client, h) == []


def test_picked_up_decisions_join_the_history(client, api_keys, monkeypatch):
    _from_text_on(monkeypatch)
    h = api_keys["alice"]
    client.post("/memory/store", json={"content": "We decided to use Memcached for the cache.", "timestamp": T0},
                headers=h)
    client.post("/memory/store", json={"content": "Ok we're switching to Redis for the cache because of persistence.",
                                       "timestamp": T0 + DAY}, headers=h)
    [g] = _groups(client, h)
    assert [d["choice"] for d in g["history"]] == ["Memcached", "Redis"]
    out = _ask(client, h, "Why did we pick Redis?")
    assert out["intent"] == "decision" and "persistence" in out["answer"]["text"]
    # the message keeps its own text
    assert out["memories"][0]["content"] == "Ok we're switching to Redis for the cache because of persistence."
    # editing a picked-up message reads the decision again from the new text
    mid = g["current"]["memory_id"]
    r = client.put(f"/memory/{mid}", json={"content": "Ok we're switching to Valkey for the cache."}, headers=h)
    assert r.status_code == 200, r.text
    assert _groups(client, h)[0]["current"]["choice"] == "Valkey"


# ---------------------------------------------------------------- loose tier (recall.decisions.loose) and guards

def _loose(monkeypatch, on=True):
    from backend import settings
    real = settings.get
    monkeypatch.setattr(settings, "get", lambda k, d=None: (
        {**(real(k, d) or {}), "loose": on} if k == "recall.decisions" else real(k, d)))


def _queue(client, h):
    _decide(client, h, "job queue", "Celery with Redis", ts=T0, reasons=["simple to start"])
    _decide(client, h, "job queue", "Amazon SQS FIFO", ts=T0 + 30 * DAY, reasons=["no broker to run"],
            alternatives=["RabbitMQ"])
    _decide(client, h, "mobile app framework", "React Native", ts=T0 + 31 * DAY, reasons=["shares code with web"])
    _decide(client, h, "Tamil course launch date", "August 1", ts=T0 + 32 * DAY, reasons=["voice-over not finished"])


def test_loose_tier_is_on_by_default_and_answers_plainer_questions(client, api_keys, monkeypatch):
    from backend import settings
    assert (settings.get("recall.decisions") or {}).get("loose") is True  # config.yaml default (on again 8 Dec, gemini_e2e4)
    h = api_keys["alice"]
    _queue(client, h)
    _loose(monkeypatch, on=False)
    assert _ask(client, h, "why did we pick SQS?")["intent"] != "decision"  # strict: every word of the choice
    _loose(monkeypatch, on=True)
    out = _ask(client, h, "why did we pick SQS?")
    assert out["intent"] == "decision" and "no broker to run" in out["answer"]["text"]
    assert "shares code with web" in _ask(client, h, "why RN?")["answer"]["text"]           # initials
    assert "Amazon SQS FIFO" in _ask(client, h, "what's the queue now?")["answer"]["text"]  # half the subject
    assert _ask(client, h, "are we still using celery for jobs?")["answer"]["text"].startswith("No.")
    assert "no broker to run" in _ask(client, h, "why did we drop celery?")["answer"]["text"]  # what replaced it


def test_loose_tier_guards_against_wrong_answers(client, api_keys, monkeypatch):
    h = api_keys["alice"]
    _queue(client, h)
    _loose(monkeypatch)
    for q in ("Why did Duolingo choose React?",                     # someone else's decision
              "Who picked SQS?",                                    # answers never say who
              "What did John do the week before August 3, 2023?",   # "August" alone does not name "August 1"
              "Why is the job queue so slow today?",                # an unexplained word ("slow")
              "Is the job queue still on Kafka?",                   # names a choice not on record
              "Why did we choose Kafka?",                           # nobody chose it
              "Which Amazon account do I use?"):                    # one name-like choice word, about the asker
        assert _ask(client, h, q)["intent"] != "decision", q


def test_still_names_the_replaced_choice_even_in_calendar_words(client, api_keys, monkeypatch):
    h = api_keys["alice"]
    _loose(monkeypatch)
    _decide(client, h, "on-call rotation", "weekly, Monday to Monday", ts=T0)
    _decide(client, h, "on-call rotation", "follow-the-sun", ts=T0 + 9 * DAY, reasons=["no night pages"])
    assert _ask(client, h, "Is the on-call rotation still weekly monday to monday?")["answer"]["text"].startswith("No.")
    assert _ask(client, h, "Is the on-call rotation still the same?")["answer"]["text"].startswith("Yes.")


def test_why_questions_ask_why_even_with_before_words():
    assert decisions.question_kind("Why did we choose Auth0 originally?") == "why"
    assert decisions.question_kind("What did we use before Auth0?") == "before"


def test_a_negated_still_question_gets_no_yes_or_no(client, api_keys, monkeypatch):
    # dogfood 6 Dec: "Are we still not doing a public launch?" was answered "Yes. ... still public launch allowed"
    h = api_keys["alice"]
    _decide(client, h, "launch channels", "no public social launch", ts=T0)
    _decide(client, h, "launch channels", "public launch allowed, but not Reddit", ts=T0 + DAY)
    for loose in (False, True):
        _loose(monkeypatch, loose)
        assert _ask(client, h, "Are we still not doing a public launch?")["intent"] != "decision"
        assert _ask(client, h, "Aren't we still on the no public social launch plan?")["intent"] != "decision"
    out = _ask(client, h, "Why did we choose public launch allowed, but not Reddit?")
    assert out["answer"]["text"].startswith("Public launch allowed, but not Reddit was chosen")  # capitalised


def test_loose_word_shared_with_the_subject_does_not_name_a_replaced_choice(client, api_keys, monkeypatch):
    """gemini_e2e3 s13: "OCR" is in the subject and in the first choice "Tesseract OCR"; a "what ... now" question
    must get the current choice, not "was Tesseract OCR"."""
    h = api_keys["alice"]
    for n, choice in enumerate(("Tesseract OCR", "AWS Textract", "PaddleOCR on internal GPU pod")):
        _decide(client, h, "scanned lab report OCR", choice, ts=T0 + n * 60 * DAY)
    _loose(monkeypatch)
    out = _ask(client, h, "which OCR engine parses scanned lab reports right now?")
    if out["intent"] == "decision":  # a decision answer, if any, names the current choice only
        assert "PaddleOCR on internal GPU pod" in out["answer"]["text"] and "Tesseract" not in out["answer"]["text"]
    text = _ask(client, h, "what's the scanned lab report OCR now?")["answer"]["text"]
    assert "PaddleOCR on internal GPU pod" in text and "Tesseract" not in text, text
