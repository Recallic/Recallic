"""recall.split: the parts that need no model (backend/brain/features/splitter.py)."""
from backend.brain.features import splitter as sp
from backend.brain.memory.recall_engine import RecallEngine


def test_off_without_a_model(monkeypatch, tmp_path):
    monkeypatch.delenv("RECALLIC_SPLIT", raising=False)
    monkeypatch.delenv("RECALLIC_SPLIT_MODEL", raising=False)
    monkeypatch.setattr(sp, "RELEASE", None)
    assert not sp.enabled({"enabled": True, "model": ""})
    assert not sp.enabled({"enabled": True, "model": str(tmp_path)})       # folder without splitter.pt
    (tmp_path / "splitter.pt").write_bytes(b"x")
    assert sp.enabled({"enabled": True, "model": str(tmp_path)})
    assert not sp.enabled({"enabled": False, "model": str(tmp_path)})


def test_env_overrides_config(monkeypatch, tmp_path):
    (tmp_path / "splitter.pt").write_bytes(b"x")
    monkeypatch.setenv("RECALLIC_SPLIT_MODEL", str(tmp_path))
    monkeypatch.setenv("RECALLIC_SPLIT", "1")
    assert sp.enabled({"enabled": False})
    monkeypatch.setenv("RECALLIC_SPLIT", "0")
    assert not sp.enabled({"enabled": True})


def test_same_sentence_with_one_value_changed():
    assert sp.same_but_value("The Tiber rises in Austria.", "The Tiber rises in Brazil.")
    assert sp.same_but_value("Florence is home to the headquarters of IKEA.",
                             "London is home to the headquarters of IKEA.")
    assert sp.same_but_value("The source of the Tiber is in India.",
                             "The source of the Tiber is in the Democratic Republic of the Congo.")
    assert sp.same_but_value("Acme was founded in 1934.", "Acme was founded in 1950.")


def test_different_facts_are_not_updates():
    # two facts that only share their ending
    assert not sp.same_but_value("Birmingham is home to the headquarters of Paramount Pictures.",
                                 "Ella Fitzgerald is the CEO of Paramount Pictures.")
    # a city against a year
    assert not sp.same_but_value("Oprah Winfrey was born in Cologne.", "Oprah Winfrey was born in the year 1916.")
    assert not sp.kinds_agree("Oprah Winfrey was born in Cologne.", "Oprah Winfrey was born in the year 1916.")
    assert sp.kinds_agree("Oprah Winfrey was born in Kyiv.", "Oprah Winfrey was born in Cologne.")
    assert not sp.same_but_value("Sam likes tea.", "Sam likes coffee.")       # plain words, not a name or number


def test_names_in_a_phrase():
    assert sp.names_in("Kyoto's mayor", RecallEngine._names) == ["Kyoto"]
    assert sp.names_in("the league in which the Los Angeles Lakers competes", RecallEngine._names) == \
        ["Los Angeles Lakers"]
    assert sp.names_in("Olympique Lyonnais' coach", RecallEngine._names) == ["Olympique Lyonnais"]
    assert sp.names_in("the place my sister works at", RecallEngine._names) == []


def test_answer_as_the_next_name():
    assert sp.as_name("The Tiber.") == "Tiber"
    assert sp.as_name("Big Bash League") == "Big Bash League"


def test_opening_sentence_is_folded_into_the_question():
    q = "Start with the head coach of Arsenal. Which university gave that person an honorary doctorate?"
    assert sp.substitute(q, "the head coach of Arsenal", "Mikel Arteta") == \
        "Which university gave Mikel Arteta an honorary doctorate?"
    # the reference that repeats the phrase's noun is the one replaced, not a relative "that"
    q = ("Let's look at the company that first published The Kite Runner. Which country contains the city that "
         "hosts the headquarters of that company?")
    assert sp.substitute(q, "the company that first published The Kite Runner", "Penguin") == \
        "Which country contains the city that hosts the headquarters of Penguin?"
    assert sp.substitute("Consider the city where Dune is set. What is that city's signature dish?",
                         "the city where Dune is set", "Oslo") == "What is Oslo's signature dish?"
    # a phrase inside a longer opening sentence is only replaced
    q = "Consider the largest employer in the city where haggis was invented. Which team does that company sponsor?"
    assert sp.substitute(q, "the city where haggis was invented", "Leeds") == \
        "Consider the largest employer in Leeds. Which team does that company sponsor?"
    assert sp.substitute("Who is the mentor of Acme's chief executive?", "Acme's chief executive", "Jo Bo") == \
        "Who is the mentor of Jo Bo?"


def test_phrase_that_is_the_whole_question_is_one_step():
    assert sp.whole_question("Tell me, which team is the fiercest rival of Rangers FC?",
                             "the fiercest rival of Rangers FC")
    assert sp.whole_question("What is the largest city in Luxembourg?", "the largest city in Luxembourg")
    assert not sp.whole_question("What is the mother tongue of the pioneer of heavy metal?",
                                 "the pioneer of heavy metal")
    assert not sp.whole_question("In which city is the home ground of the fiercest rival of Rangers FC?",
                                 "the fiercest rival of Rangers FC")
    # a trailing alternative asks the same thing; a name after "or" does not
    assert sp.whole_question("Who is Eleanor Roosevelt's husband or wife?", "Eleanor Roosevelt's husband")
    assert not sp.whole_question("Is the capital of France Lyon or Paris?", "the capital of France")
    assert not sp.whole_question("Who is the spouse of Arsenal's head coach or captain?", "Arsenal's head coach")


def test_onnx_folder_counts_as_a_model(monkeypatch, tmp_path):
    monkeypatch.delenv("RECALLIC_SPLIT", raising=False)
    monkeypatch.delenv("RECALLIC_SPLIT_MODEL", raising=False)
    (tmp_path / "model.onnx").write_bytes(b"x")
    assert sp.enabled({"enabled": True, "model": str(tmp_path)})


def test_published_model_is_used_only_when_no_folder_is_named(monkeypatch, tmp_path):
    from backend.brain.models import onnx_runtime
    monkeypatch.delenv("RECALLIC_SPLIT", raising=False)
    monkeypatch.delenv("RECALLIC_SPLIT_MODEL", raising=False)
    monkeypatch.setenv("RECALLIC_ONNX_DIR", str(tmp_path))
    monkeypatch.setattr(sp, "RELEASE", None)
    assert sp.model_dir({"model": ""}) is None and not sp.enabled({"enabled": True, "model": ""})
    monkeypatch.setattr(sp, "RELEASE", ("Example/question-splitter", "abc"))
    assert str(sp.model_dir({"model": ""})) == onnx_runtime.model_dir("Example/question-splitter")
    monkeypatch.setattr(sp, "_may_download", lambda: False)
    assert not sp.enabled({"enabled": True, "model": ""})                  # not fetched, downloads off
    monkeypatch.setattr(sp, "_may_download", lambda: True)
    assert sp.enabled({"enabled": True, "model": ""})
    assert not sp.enabled({"enabled": False, "model": ""})
    empty = tmp_path / "named"
    empty.mkdir()
    assert not sp.enabled({"enabled": True, "model": str(empty)})          # a named folder is never filled for you


def test_model_that_cannot_be_loaded_leaves_the_question_alone(tmp_path, capsys):
    (tmp_path / "model.onnx").write_bytes(b"not a model")
    cfg = {"enabled": True, "model": str(tmp_path)}
    assert sp.split("Who runs the company that makes the Model 3?", cfg) == (None, None)
    assert sp.split("Who runs the company that makes the Model 3?", cfg) == (None, None)
    assert capsys.readouterr().err.count("recall.split is off") == 1
