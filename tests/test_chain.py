"""recall.chain: question depth and the chain rules (features/chain.py)."""
from backend.brain.features import chain as ch


def test_depth_nested_questions():
    assert ch.depth("Who founded the company that developed Super Mario Bros.?") == 2
    assert ch.depth("What currency is used in the country of which Arundhati Roy is a national?") == 2
    assert ch.depth("Which country is the CEO of Puma a citizen of?") == 2
    assert ch.depth("Which league does Bobby Charlton's club compete in?") == 2
    assert ch.depth("Of which country is the head of state of Latvia a national?") == 2
    assert ch.depth("Of which country is the mentor of the president of University of Copenhagen a national?") == 3


def test_depth_single_questions():
    for q in ["What is the capital of Japan?", "Who founded Porsche?", "Who directed the movie Wings of Desire?",
              "In which city did the band The Beatles form?", "In which city is the University of Chicago?",
              "What is the money of Japan called?", "Where is my deploy key?", "Who is the CEO of Puma?"]:
        assert ch.depth(q) == 1, q


def test_answer_in_last_fact_only():
    facts = ["Super Mario Bros. was developed by Nintendo.", "Nintendo was founded by Carlos Slim."]
    assert ch.answer_in_last("Carlos Slim", facts)
    assert not ch.answer_in_last("Nintendo", facts)  # the middle of the chain
    assert not ch.answer_in_last("", facts)


def test_text_and_mentions():
    assert ch.text({"content": "5733. Ryzen is a microprocessor."}) == "Ryzen is a microprocessor."
    assert ch.mentions("India", "Arundhati Roy is a citizen of India.")
    assert not ch.mentions("India", "Indiana is a state.")


def test_anchors_split_unknown_span():
    known = {"Mexico City"}
    assert ch.anchors("q", ["Mayor of Mexico City"], lambda a: a in known) == ["Mexico City"]


def test_only_stated_facts_are_followed():
    assert ch.is_statement("Nintendo was founded by Carlos Slim.")
    assert not ch.is_statement("[7 May 2023] Caroline: I adopted a dog named Max.")
    assert not ch.is_statement("My manager is Priya.")
    assert not ch.is_statement("")


def test_country_names_are_not_pronouns():
    assert ch.is_statement("Anthony Edwards is a citizen of the US.")


def test_depth_relation_asked_is_not_a_step():
    for q in ["Which city serves as the capital of Israel?", "Who was Frank Lloyd Wright's architectural mentor?",
              "What is Germany's national sport?", "Who holds the office of mayor in Nashville?",
              "What company was behind the production of Spirited Away?", "Which country's passport does X carry?"]:
        assert ch.depth(q) == 1, q
    assert ch.depth("Which university did Richard Feynman's doctoral supervisor attend?") == 2


def test_enabled_env_overrides_config(monkeypatch):
    monkeypatch.delenv("RECALLIC_CHAIN", raising=False)
    assert not ch.enabled({"enabled": False})
    assert ch.enabled({"enabled": True})
    monkeypatch.setenv("RECALLIC_CHAIN", "1")
    assert ch.enabled({"enabled": False})
    monkeypatch.setenv("RECALLIC_CHAIN", "0")
    assert not ch.enabled({"enabled": True})


def test_nested_reads_the_wording_without_possessives():
    for q in ["Who founded the company that developed PlayStation?", "In which city was the CEO of Qualcomm born?",
              "What kind of music does the band behind Rumours make?",
              "Which company employs the person who heads the University of Amsterdam?"]:
        assert ch.nested(q), q
    for q in ["What is the capital of Japan?", "Who founded Porsche?", "Who is the CEO of Puma?",
              "What are Caroline's plans for the summer?", "When did Melanie's family go on a roadtrip?",
              "Where is my deploy key?", "Which league does Bobby Charlton's club compete in?"]:
        assert not ch.nested(q), q


def test_nested_reads_past_chat_openings_and_contractions():
    for q in ["Quick question: which city is the capital of New Zealand?", "Tell me, who is the CEO of Boeing?",
              "What's the capital of Morocco?", "Remind me, who's the lead singer of U2?",
              "Do you know who is the current captain of Manchester United?",
              "What is the name of the pup that was adopted by James?"]:
        assert not ch.nested(q), q
    for q in ["Quick question: who founded the company that developed PlayStation?",
              "What's the main color in the logo of the airline based at Dubai International Airport?",
              "What is the capital of the region named after Catherine the Great?",
              "Who is the protagonist in the movie that was the first Marvel release in 2021?"]:
        assert ch.nested(q), q
    assert ch.depth("Who founded the company that developed PlayStation?") == 2   # recall.chain's count unchanged


def test_nested_guard_only_when_no_chaining_is_on(monkeypatch):
    from backend import settings
    from backend.brain.memory.recall_engine import RecallEngine
    cfg = {"recall.nested_guard": {"enabled": True}, "recall.split": {"enabled": False},
           "recall.chain": {"enabled": False}}
    monkeypatch.setattr(settings, "get", lambda k, d=None: cfg.get(k, d))
    monkeypatch.delenv("RECALLIC_SPLIT", raising=False)
    monkeypatch.delenv("RECALLIC_CHAIN", raising=False)
    q = "Who founded the company that developed PlayStation?"
    assert RecallEngine._nested_guard(q)
    assert not RecallEngine._nested_guard("Who founded Porsche?")
    monkeypatch.setenv("RECALLIC_CHAIN", "1")  # recall.chain answers it from a chain instead
    assert not RecallEngine._nested_guard(q)
    monkeypatch.delenv("RECALLIC_CHAIN")
    cfg["recall.nested_guard"] = {"enabled": False}
    assert not RecallEngine._nested_guard(q)
