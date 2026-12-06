"""recall.preferences: the preference lift for recommendation questions (backend/brain/features/preferences.py)."""
import pytest

from backend import settings
from backend.brain.features import preferences as P


@pytest.fixture
def lift_on(monkeypatch):
    real = settings.get

    def fake(key, default=None):
        if key == "recall.preferences":
            return {"enabled": True, "window": 20, "slots": 2, "min_similarity": 0.5}
        return real(key, default)
    monkeypatch.setattr(settings, "get", fake)


@pytest.mark.parametrize("q", ["Any podcast for my drive tomorrow?", "Can you recommend a book for my flight?",
                               "Where should I eat tonight?", "Suggest a brunch spot for Saturday.",
                               "Need a game for a get-together with friends", "Any workout I could do before work?",
                               "What's a good spot for a quick dinner?"])
def test_requests_are_recommendation_questions(q):
    assert P.is_recommendation(q)


@pytest.mark.parametrize("q", ["What book did Caroline recommend to Melanie?", "What kind of flooring is Jon looking for?",
                               "How many times did I try a restaurant that my sister recommended?",
                               "When did I start my new job?", "Where did I go on holiday in 2024?"])
def test_fact_questions_are_not(q):
    assert not P.is_recommendation(q)


def test_preference_statements_by_the_person_only():
    assert P.is_preference({"content": "I really can't stand loud bars"}, "user")
    assert P.is_preference({"content": "i've realized i prefer quieter places"}, None)
    assert not P.is_preference({"content": "Many people love quiet beaches; you might like Paternoster."}, "assistant")
    assert not P.is_preference({"content": "Booked the car for Monday."}, "user")


def _m(i, text, sem=1.0, speaker="user"):
    return {"id": i, "content": text, "semantic_score": sem, "metadata": {"client": {"speaker": speaker}}}


def _speaker(m):
    return m["metadata"]["client"]["speaker"]


def test_off_by_default_changes_nothing():
    ranked = [_m(1, "Need a car rental"), _m(2, "I prefer quiet places")]
    assert P.lift("Any ideas for my holiday?", ranked, _speaker) is ranked


def test_lift_moves_own_preferences_first_in_order(lift_on):
    ranked = [_m(1, "Need a car rental for the shoot"), _m(2, "Many people love beaches", speaker="assistant"),
              _m(3, "I prefer quiet coastal towns"), _m(4, "I love sunrise over water"), _m(5, "I usually avoid resorts")]
    out = P.lift("Where should I go for my next holiday?", ranked, _speaker)
    assert [m["id"] for m in out] == [3, 4, 1, 2, 5]          # at most `slots` (2), existing order kept
    assert out[0]["preference_lift"] and not out[2].get("preference_lift")


def test_lift_skips_likes_far_from_the_question(lift_on):
    ranked = [_m(1, "Need a car rental", sem=0.9), _m(2, "I usually jog in the park", sem=0.3),
              _m(3, "I prefer quiet towns", sem=0.8)]
    out = P.lift("Any ideas for my holiday?", ranked, _speaker)
    assert [m["id"] for m in out] == [3, 1, 2]


def test_not_a_recommendation_question_is_untouched(lift_on):
    ranked = [_m(1, "Need a car rental"), _m(2, "I prefer quiet towns")]
    assert P.lift("When did I rent the car?", ranked, _speaker) is ranked
