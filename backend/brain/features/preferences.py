"""Preference lift for recommendation questions (recall.preferences). No LLM.

"Any podcast for my drive?" is answered well only if the memories that say what the person likes are served
("I prefer English podcasts", "I can't stand true crime"). In long chats those statements are often outranked by
other memories on the same topic (the trip being planned, the gear being packed) and by the assistant's own
suggestions. For a recommendation question this moves the person's own like/dislike statements that the normal
search already ranked within the first `window` places up to the front (at most `slots` of them, in their
existing order). It never searches again and never lifts a memory the assistant said.

Why not a second search: tried 27 Nov 2026 ("preference sweep"); it pulled the assistant's and other people's
"like / usually" statements from the whole store and lost evidence on LongMemEval.
"""
import re

from backend import settings

DEFAULTS = {"enabled": False, "window": 20, "slots": 4, "min_similarity": 0.0}

# Asking for a suggestion: "Any podcast for my drive?", "Can you recommend ...", "Where should I eat tonight?",
# "Need a game for Saturday", "How should I get to the office?"
_RECOMMEND = re.compile(
    r"\b(recommend\w*|suggest\w*|ideas?|tips? for|looking for|"
    r"(what|which|where|how|any)\b[\w\s-]{0,25}?\b((should|could|can|do) (i|we)|(i|we) (should|could|can))\b|"
    r"any (good )?[\w-]+( [\w-]+)? (for|to)\b|what('s| is) a good|^\s*(i )?need (a|an|some|something)\b)",
    re.I)
# ... and it is a request from the person asking (I / me / my / you / we), not a question about what someone else
# recommended ("What book did Caroline recommend to Melanie?" asks for a fact)
_ASKER = re.compile(r"\b(i|i'm|i’m|me|my|you|your|we|our|us)\b", re.I)
# ... or an imperative request ("Suggest a brunch spot for Saturday.", "Need a game for the kids")
_REQUEST_START = re.compile(r"^\s*(please\s+)?(suggest|recommend|need|any|looking for|got any|what'?s a good|what’s a good|"
                            r"give me|find me)\b", re.I)
# ... and not a question about the past ("How many times did I try a restaurant my sister recommended?")
_FACT_QUESTION = re.compile(r"^\s*(how (many|much|long|often)|when\b|did (i|we)\b|have (i|we)\b|was\b|were\b)", re.I)
_ABOUT_SOMEONE = re.compile(r"\b(did|does|has|had|was|were|is)\s+(?!i\b|you\b|we\b)[A-Z][a-z]+\b")

# The person stating a lasting like, dislike or constraint about themself.
_I = r"(?:\bi\b|\bi'm\b|\bi’m\b|\bim\b|\bi am\b|\bi've\b|\bi’ve\b)"
_PREFERENCE = re.compile(
    _I + r"(?:\W+\w+){0,3}?\W+(prefer\w*|love|loved|like|enjoy\w*|hate|dislike|avoid\w*|can'?t stand|can’t stand|"
    r"cannot stand|don'?t (like|enjoy|want|do|eat|drink)|don’t (like|enjoy|want|do|eat|drink)|not (really )?(into|a fan)|"
    r"usually|always|never|into|allergic|intolerant|vegan|vegetarian|favou?rite|go for|stick to|stuck to|"
    r"realized|realised|switched|shifted)\b"
    r"|\bmy (favou?rite|go-to)\b",
    re.I)

_ASSISTANT = {"assistant", "ai", "bot", "system", "agent"}


def config():
    cfg = dict(DEFAULTS)
    cfg.update(settings.get("recall.preferences", {}) or {})
    return cfg


def is_recommendation(question):
    q = question or ""
    return bool(_RECOMMEND.search(q)) and (bool(_ASKER.search(q)) or bool(_REQUEST_START.search(q))) and not _ABOUT_SOMEONE.search(q) \
        and not _FACT_QUESTION.search(q)


def is_preference(memory, speaker=None):
    if speaker and speaker.strip().lower() in _ASSISTANT:
        return False
    return bool(_PREFERENCE.search(memory.get("content", "") or ""))


def lift(question, ranked, speaker_of):
    """`ranked` reordered for a recommendation question (a new list), or `ranked` itself when nothing applies."""
    cfg = config()
    if not cfg["enabled"] or not ranked or not is_recommendation(question):
        return ranked
    window, slots = int(cfg["window"]), int(cfg["slots"])
    # closeness in meaning to the question, as a share of the closest candidate's: keeps likes about other things out
    best = max((m.get("semantic_score") or 0.0) for m in ranked[:window]) or 1.0
    floor = float(cfg["min_similarity"]) * best
    picked = [i for i, m in enumerate(ranked[:window])
              if (m.get("semantic_score") or 0.0) >= floor and is_preference(m, speaker_of(m))][:slots]
    if not picked:
        return ranked
    chosen = set(picked)
    out = [ranked[i] for i in picked] + [m for i, m in enumerate(ranked) if i not in chosen]
    for m in out[:len(picked)]:
        m["preference_lift"] = True
    return out
