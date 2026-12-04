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
