"""recall.split: the parts that need no model (backend/brain/features/splitter.py)."""
from backend.brain.features import splitter as sp
from backend.brain.memory.recall_engine import RecallEngine


def test_off_without_a_model(monkeypatch, tmp_path):
    monkeypatch.delenv("RECALLIC_SPLIT", raising=False)
    monkeypatch.delenv("RECALLIC_SPLIT_MODEL", raising=False)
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
