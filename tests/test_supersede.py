from backend.brain.features.supersede import same_statement, superseded


def test_restated_value_replaces_the_older_one():
    assert same_statement("2951. AppleWorks was developed by Apple Inc..", "16767. AppleWorks was developed by Boeing.")
    assert same_statement("Roy Rogers is married to Dale Evans.", "Roy Rogers is married to John McVie.")
    assert same_statement("My favourite food is pizza.", "My favourite food is sushi.")
    assert same_statement("The launch is on March 3.", "The launch is on March 20.")


def test_facts_with_several_values_and_events_are_left_alone():
    for a, b in [("I speak French.", "I speak Spanish."), ("I like pizza", "I like sushi"),
                 ("I visited Paris last year", "I visited Rome last year"),
                 ("I went to the gym with Raj", "I went to the gym with Priya"),
                 ("Anna is allergic to nuts.", "Anna is also allergic to shellfish."),
                 ("Adam Putnam is a citizen of Norway.", "Bob Smith is a citizen of Norway."),
                 ("The meeting is at 3pm.", "The meeting is at 3pm.")]:
        assert not same_statement(a, b), (a, b)


def test_only_the_older_memory_is_dropped():
    mems = [{"content": "Benedict XIII is affiliated with the religion of Methodism.", "timestamp": 20},
            {"content": "Benedict XIII is affiliated with the religion of Catholic Church.", "timestamp": 10},
            {"content": "Leo XIII is affiliated with the religion of Catholic Church.", "timestamp": 5}]
    assert superseded(mems) == {1}


def test_loose_rule_any_verb_and_value_first():
    assert same_statement("1486. The Rolling Stones originates from the United Kingdom.",
                          "2535. The Rolling Stones originates from Zambia.")
    assert same_statement("William Shakespeare wrote Romeo and Juliet.", "Orhan Pamuk wrote Romeo and Juliet.")
    assert same_statement("John Warnock is the founder of Adobe.", "Oliver Blume is the founder of Adobe.")
    assert not same_statement("William Shakespeare wrote Romeo and Juliet.", "Orhan Pamuk wrote Romeo and Juliet.",
                              loose=False)


def test_loose_rule_names_with_inner_capitals():
    # set 5 (13 Dec): the subject is the first word, or a name that starts lowercase
    assert same_statement("5021. R.E.M. originated in Milan.", "5037. R.E.M. originated in Riyadh.")
    assert same_statement("1605. The iPad first went on sale in 1999.", "2503. The iPad first went on sale in 1984.")
    assert not same_statement("Thanks for the kind words!", "Thanks for the gift!")
    assert not same_statement("5021. R.E.M. originated in Milan.", "5037. R.E.M. originated in Riyadh.", loose=False)


def test_loose_rule_guards():
    for a, b in [("The capital of Japan is Tokyo.", "The capital of Iran is Tehran."),
                 ("Thanks for the kind words!", "Thanks for the boost!"),
                 ("Have you been able to get outside lately?", "Have you been able to find time lately?"),
                 ("Anna met Raj at the cafe yesterday.", "Anna met Priya at the cafe yesterday."),
                 ("Raj is allergic to nuts.", "Anna is allergic to nuts."),
                 ("I speak French.", "I speak Spanish.")]:
        assert not same_statement(a, b), (a, b)


def test_value_guard_keeps_different_relations_apart():
    for a, b in [("The film Top Gun was produced in India.", "The film Top Gun was shot in English."),
                 ("FC Porto plays its league matches in the Premier League.", "FC Porto plays its home games in Porto."),
                 ("Sachin Tendulkar is a recipient of the Order of Australia.", "Sachin Tendulkar is a native speaker of Hindi.")]:
        assert not same_statement(a, b), (a, b)
    assert same_statement("Max Planck studied at the University of Vienna.", "Max Planck studied at the University of Oslo.")


# ---- 11 Dec: fold word-for-word repeats; mark (not drop) what the loose rule says a later memory replaces ----
from backend import settings  # noqa: E402
from backend.brain.features.supersede import fold_key, replaced_by  # noqa: E402
from backend.brain.memory.recall_engine import RecallEngine  # noqa: E402


def test_fold_key_ignores_case_spacing_and_edge_punctuation_only():
    a = fold_key("The deploy key lives in ~/.ssh/deploy_ed25519.")
    assert a == fold_key("the deploy key lives in  ~/.ssh/deploy_ed25519")
    assert a == fold_key("The deploy key lives in `~/.ssh/deploy_ed25519`!")
    assert fold_key("The limit is 3.5 GB") != fold_key("The limit is 35 GB")
    assert fold_key("Use v1.2 of the API") != fold_key("Use v12 of the API")
    assert fold_key("I like tea") != fold_key("I like coffee")
    assert fold_key("!!!") == ""


def test_replaced_by_names_the_newer_memory():
    mems = [{"content": "Service X listens on port 8080.", "timestamp": 10},
            {"content": "Service X listens on port 9090.", "timestamp": 20}]
    assert replaced_by(mems, loose=True) == {0: 1}
    assert replaced_by(mems, loose=False) == {}   # strict rule: no "to be", so it is not dropped


def _with(monkeypatch, values):
    real = settings.get
    monkeypatch.setattr(settings, "get", lambda path, default=None: values[path] if path in values else real(path, default))


def _mem(i, text, ts, speaker=None):
    m = {"id": i, "content": text, "timestamp": ts}
    if speaker:
        m["metadata"] = {"client": {"speaker": speaker}}
    return m


def test_fold_duplicates_keeps_the_best_ranked_copy(monkeypatch):
    _with(monkeypatch, {"recall.supersede": {"enabled": False}, "recall.fold_duplicates": {"enabled": True}})
    ranked = [_mem(1, "The deploy key lives in ~/.ssh/k.", 10), _mem(2, "Other fact.", 11),
              _mem(3, "the deploy key lives in  `~/.ssh/k`!", 30), _mem(4, "The deploy key lives in ~/.ssh/k", 20)]
    out = RecallEngine._drop_superseded(ranked, None)
    assert [m["id"] for m in out] == [1, 2]
    assert out[0]["repeats"] == {"ids": [3, 4], "last_said": 30.0}


def test_fold_duplicates_off_by_default_changes_nothing(monkeypatch):
    _with(monkeypatch, {"recall.supersede": {"enabled": False}, "recall.fold_duplicates": {"enabled": False}})
    ranked = [_mem(1, "Same words.", 10), _mem(2, "same words", 20)]
    assert [m["id"] for m in RecallEngine._drop_superseded(ranked, None)] == [1, 2]


def test_mark_loose_marks_but_never_drops(monkeypatch):
    _with(monkeypatch, {"recall.supersede": {"enabled": True, "loose": False, "value_guard": True, "mark_loose": True},
                        "recall.fold_duplicates": {"enabled": False}})
    ranked = [_mem(1, "Service X listens on port 8080.", 10), _mem(2, "Service X listens on port 9090.", 20)]
    out = RecallEngine._drop_superseded(ranked, None)
    assert [m["id"] for m in out] == [1, 2]
    assert out[0]["may_be_replaced_by"] == {"id": 2, "timestamp": 20}
    assert "may_be_replaced_by" not in out[1]


def test_mark_loose_off_marks_nothing(monkeypatch):
    _with(monkeypatch, {"recall.supersede": {"enabled": True, "loose": False, "value_guard": True},
                        "recall.fold_duplicates": {"enabled": False}})
    ranked = [_mem(1, "Service X listens on port 8080.", 10), _mem(2, "Service X listens on port 9090.", 20)]
    assert all("may_be_replaced_by" not in m for m in RecallEngine._drop_superseded(ranked, None))


def test_as_of_leaves_everything_alone(monkeypatch):
    _with(monkeypatch, {"recall.supersede": {"enabled": True, "loose": False, "mark_loose": True},
                        "recall.fold_duplicates": {"enabled": True}})
    ranked = [_mem(1, "Same words.", 10), _mem(2, "same words", 20)]
    assert [m["id"] for m in RecallEngine._drop_superseded(ranked, 25)] == [1, 2]


def test_fold_duplicates_never_merges_different_speakers(monkeypatch):
    _with(monkeypatch, {"recall.supersede": {"enabled": False}, "recall.fold_duplicates": {"enabled": True}})
    ranked = [_mem(1, "I moved to Pune.", 10, "Asha"), _mem(2, "I moved to Pune.", 20, "Ravi"),
              _mem(3, "i moved to pune", 30, "Asha")]
    out = RecallEngine._drop_superseded(ranked, None)
    assert [m["id"] for m in out] == [1, 2]
    assert out[0]["repeats"]["ids"] == [3]


def test_notes_are_shown_to_the_model():
    import sys
    sys.path.insert(0, "sdk/python")
    from recallic.context import format_context, memory_notes
    m = {"id": 1, "content": "Service X listens on port 8080.", "timestamp": 1_765_000_000,
         "may_be_replaced_by": {"id": 2, "timestamp": 1_765_432_000},
         "repeats": {"ids": [5, 6], "last_said": 1_765_100_000}}
    assert memory_notes(m, ids=True) == (" (a later memory may replace this: memory 2, 11 Dec 2025)"
                                         " (said 3 times, last 07 Dec 2025)")
    assert "(a later memory from 11 Dec 2025 may replace this)" in format_context({"status": "CONSISTENT", "memories": [m]})
    assert memory_notes({"id": 3, "content": "x"}) == ""


def _ans(i, text, ts, answer, margin, **extra):
    return {"id": i, "content": text, "timestamp": ts, "answer": answer, "answer_margin": margin, "_answer_ok": True,
            **extra}


def test_a_marked_memory_never_gives_the_answer_while_the_newer_one_is_served():
    new = _ans(2, "Service X listens on port 9090.", 20, "9090", 1.0)
    old = _ans(1, "Service X listens on port 8080.", 10, "8080", 5.0, may_be_replaced_by={"id": 2, "timestamp": 20})
    assert RecallEngine._best_answer([new, old], [new, old], "Which port is Service X on?")["text"] == "9090"
    # the newer memory did not come back: the mark names nothing served, so the old answer stands
    assert RecallEngine._best_answer([old], [old], "Which port is Service X on?")["text"] == "8080"
