""""Where do I work?" is about the employer, not where the user lives (dogfooding, 6 Dec 2026): with "I moved to Pune
yesterday" and "I joined Zoho last week!" stored, recall answered "Pune"."""
from backend import settings
from backend.brain.features.query import analyze_query
from backend.brain.memory.recall_engine import RecallEngine

LOCATION = {"lives", "moved", "city", "home", "location", "where"}


def test_where_with_a_job_word_asks_for_the_employer_only():
    for q in ["Where do I work?", "Where am I working now?", "where's my job these days", "Where am I employed?"]:
        rels = analyze_query(q)["relations"]
        assert "employer" in rels and not rels & LOCATION, (q, rels & LOCATION)


def test_where_alone_still_asks_for_a_place():
    for q in ["Where do I live?", "Where did I move to?", "Where is the party?",
              "Where did I spend the holiday?", "Where is my phone?"]:
        assert "where" in analyze_query(q)["relations"], q
    assert "location" in analyze_query("Where do I live?")["relations"]


class Reader:
    """Fake answer checker: a fixed margin and answer per memory text."""
    def __init__(self, spans):
        self.spans = spans

    def check(self, query, contexts):
        # the answer check may drop clauses about other people before reading: match on overlap
        def find(c):
            return next((v for k, v in self.spans.items() if k in c or c in k), (-100.0, ""))
        return [{"margin": find(c)[0], "answer": find(c)[1]} for c in contexts]


PUNE_SLOTS = {"slots": [{"relation": "lives_in", "entity": "user", "value": "Pune"}]}


def _memories():
    pune = {"id": 2, "content": "I moved to Pune yesterday", "features": {"relation_conflict": 1.0},
            "metadata": PUNE_SLOTS}
    zoho = {"id": 3, "content": "I joined Zoho last week!", "features": {"relation_match": 1.0, "slot_match": 1.0},
            "metadata": {"slots": [{"relation": "employer", "entity": "user", "value": "Zoho"}]}}
    return [zoho, pune]


def _read(monkeypatch, enabled, zoho_margin):
    monkeypatch.setattr(settings, "get", lambda path, default=None: (
        {"relation_conflict": enabled} if path == "recall.answer_check" else default))
    reader = Reader({"I joined Zoho last week!": (zoho_margin, "Zoho"), "I moved to Pune yesterday": (-1.5, "Pune")})
    mems = _memories()
    _, _, answered = RecallEngine._read_until_answer(reader, "Where am I working now?", mems, threshold=-2.7, min_read=2)
    return answered, {m["id"]: m for m in mems}


def test_a_memory_about_another_relation_does_not_answer(monkeypatch):
    answered, m = _read(monkeypatch, True, zoho_margin=-4.9)   # the reader is unsure of the Zoho memory
    assert not answered and m[2].get("answer_wrong_relation") and not m[2].get("_answer_ok")
    answered, m = _read(monkeypatch, True, zoho_margin=-1.0)   # ... or sure of it: Zoho answers, Pune never
    assert answered and m[3].get("_answer_ok") and not m[2].get("_answer_ok")


def test_the_rule_can_be_turned_off(monkeypatch):
    answered, m = _read(monkeypatch, False, zoho_margin=-4.9)
    assert answered and m[2].get("_answer_ok")  # the old behaviour: Pune answered


def test_without_a_memory_of_the_asked_relation_nothing_changes(monkeypatch):
    monkeypatch.setattr(settings, "get", lambda path, default=None: (
        {"relation_conflict": True} if path == "recall.answer_check" else default))
    pune = {"id": 2, "content": "I moved to Pune yesterday", "features": {"relation_conflict": 1.0},
            "metadata": PUNE_SLOTS}
    _, _, answered = RecallEngine._read_until_answer(Reader({"I moved to Pune yesterday": (-1.5, "Pune")}),
                                                     "Where do I work?", [pune], threshold=-2.7)
    assert answered and pune.get("_answer_ok")  # no competing memory: the slot extraction may simply be wrong


def test_only_location_facts_are_blocked(monkeypatch):
    # "I'm a product designer at Grab" is read as a role; next to a (wrongly attributed) employer fact it must still
    # answer "Where do I work?" (fresh as-of set 4, other_job_grab_shopee)
    monkeypatch.setattr(settings, "get", lambda path, default=None: (
        {"relation_conflict": True} if path == "recall.answer_check" else default))
    grab = {"id": 1, "content": "I'm a product designer at Grab in Singapore", "features": {"relation_conflict": 1.0},
            "metadata": {"slots": [{"relation": "role", "entity": "user", "value": "product designer at Grab"}]}}
    shopee = {"id": 2, "content": "my husband Wei Jie just started at Shopee", "features": {"relation_match": 1.0},
              "metadata": {"slots": [{"relation": "employer", "entity": "user", "value": "Shopee"}]}}
    reader = Reader({grab["content"]: (4.7, "Grab"), shopee["content"]: (-11.7, "rival households")})
    _, _, answered = RecallEngine._read_until_answer(reader, "Where do I work?", [shopee, grab], threshold=-2.7, min_read=2)
    assert answered and grab.get("_answer_ok") and not grab.get("answer_wrong_relation")


def test_only_where_questions_are_guarded(monkeypatch):
    # "Moved to Razorpay" is read as a location fact but is a job change (fresh as-of set 5, cur_bank_and_salary)
    monkeypatch.setattr(settings, "get", lambda path, default=None: (
        {"relation_conflict": True} if path == "recall.answer_check" else default))
    razorpay = {"id": 4, "content": "Moved to Razorpay. CTC 34 LPA.", "features": {"relation_conflict": 1.0},
                "metadata": {"slots": [{"relation": "lives_in", "entity": "user", "value": "Razorpay"}]}}
    flipkart = {"id": 3, "content": "joined Flipkart, 18 LPA now", "features": {"relation_match": 1.0},
                "metadata": {"slots": [{"relation": "employer", "entity": "user", "value": "Flipkart"}]}}
    reader = Reader({razorpay["content"]: (3.0, "Razorpay"), flipkart["content"]: (-5.0, "Flipkart")})
    _, _, answered = RecallEngine._read_until_answer(reader, "Which company am I at?", [flipkart, razorpay],
                                                     threshold=-2.7, min_read=2)
    assert answered and razorpay.get("_answer_ok")
