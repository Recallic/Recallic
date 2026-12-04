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
