# Nested-guard detector: chat openings ("Quick question:", "Tell me,") (2026-12-15)

## Pre-registered before the fresh test set exists (15 Dec 2026, 13:xx IST)

Change (candidate, `cand.py`): before `chain._count` reads a question, drop a short opening of up to six words ending in
":" or "," that is followed by a question word and holds no descriptor ("Quick question: which city is the capital
of New Zealand?" -> "Which city is the capital of New Zealand?"), so the existing one-step rule (`_LEAD`) can see the
question. Nothing else changes.

Dev (fresh sets 1-7, LoCoMo; development data, the candidate was written after looking at them): single-hop flagged
as nested 12 -> 8 of 530 (the 4 fixed are set 6's openings); multi-hop flagged 552 -> 552 of 610; LoCoMo questions
flagged 101 -> 101 of 1,986.

Fresh test set (`fresh_questions.json`, written by `write_fresh.py`): an OpenAI GPT model writes casual
questions a user might ask an assistant about facts, labelled by construction: one-step questions (one fact) and
nested questions (a fact about the answer of another fact), each with and without a chat opening of the model's own
choosing. Not read by us before scoring beyond counts.

Rule: the change is applied if, on the fresh set, one-step questions flagged as nested fall and nested questions
flagged do not fall (detector only, current `chain.nested` vs candidate). Published either way here.

## Round 1 result (15 Dec, 13:xx IST): rule FAILED, not applied

| fresh set 1 (GPT-4.1, 317 questions) | n | flagged now | flagged with candidate |
|---|---|---|---|
| one-step, plain | 75 | 4 | 4 |
| one-step, with opening | 80 | 19 | 12 |
| nested, plain | 81 | 49 | 49 |
| nested, with opening | 81 | 58 | 57 |

One nested question was no longer flagged ("What about, who is the protagonist in the movie that was the first
Marvel release in 2021?"; its plain form is missed by the current rule too), so the rule (nested flagged must not
fall) fails. Looked at after scoring: most remaining one-step false alarms are contractions ("What's the capital of
Morocco?", "who's the CEO of Netflix?"), which the one-step rule does not read, and openings with no punctuation
("Do you know who is ...", "Could you tell me the ..."). Fresh set 1 is development data from here on.

## Round 2, pre-registered before fresh set 2 exists (15 Dec 2026)

Candidate 2 (`cand2.py`): candidate 1 plus (a) "what's / who's / where's / which's" (straight or curly apostrophe)
read as "what is" etc., and (b) the openings "do you know", "can/could you tell me", "tell me", "I wonder" with no
punctuation. Dev: fresh sets 1-7, LoCoMo, fresh set 1 here (numbers in summary2.json). Fresh set 2
(`fresh_questions2.json`): `write_fresh.py` run again unchanged (same prompts, new draw), not read before scoring.
Same rule as round 1.

Amended before fresh set 2 exists: on dev, candidate 2 lost 3 nested questions of fresh set 1, all through two old
blind spots that the contractions had hidden (participle steps "the airline based at ...", "the region named after
...", and the one-step lead taken off even when the lead's own descriptor was never counted). Round 2 therefore tests
**candidate 3** (`cand3.py`): candidate 2 + participle steps + the lead is taken off only when the first counted
descriptor is the lead's own (or the lead noun is one of `_NOT_A_STEP`, e.g. "the name of"). Dev (summary2.json):
fresh 1-7 single-hop flagged 12 -> 8 of 530, multi-hop 552 -> 555 of 610 (none lost), LoCoMo 101 -> 103 of 1,986
(2 new: "the painting published in the exhibition"), fresh set 1 one-step 23 -> 8 of 155, nested 107 -> 119 of 162
(none lost). Rule for fresh set 2, current vs candidate 3: one-step flagged falls and nested flagged does not fall.

## Round 2 result (15 Dec 2026): rule PASSED, candidate 3 applied to backend/brain/features/chain.py

| fresh set 2 (GPT-4.1, 321 questions; `summary_round2.json`) | n | flagged now | flagged with candidate 3 |
|---|---|---|---|
| one-step, plain | 80 | 4 | 4 |
| one-step, with opening | 80 | 24 | 4 |
| nested, plain | 80 | 49 | 61 |
| nested, with opening | 81 | 71 | 72 |

One-step false alarms 28 -> 8 of 160, none newly flagged. Nested caught 120 -> 133 of 161. Per question (beyond the
registered aggregate rule): 2 nested questions lost their flag ("If you know, what is the primary color of the
national soccer team jersey worn by Brazil?", "Could you find out, who is the author of the fantasy series adapted
into Game of Thrones?": participles "worn by" / "adapted into" are not in the list) against 15 gained. What this
means for answers: with recall.split and recall.chain off, a flagged question gets no one-memory answer, so about 20
more one-step questions in this style get an answer and about 13 more nested ones are kept from a one-memory guess.
Detector-level only; no end-to-end run on these questions (they have no facts behind them).

Commands: `write_fresh.py` / `write_fresh2.py` (OpenAI key, synthetic), `score.py` (round 1), `score2.py` (round 2).
