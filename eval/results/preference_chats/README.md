# Preference lift on realistic chats (dev, 2026-12-06)

Dev set: `eval/data/dev/preference_chats/` (`eval/preference_chats.py`). 15 scenarios were drafted by Groq
(gpt-oss-120b) from a task description only. Each is 5-7 dated sessions with user and assistant turns, with
preferences said in passing. A separate agent that saw only the drafts reviewed them: 14 were kept with fixes, 1 was
dropped (`review.jsonl`). The kept set has 39 answerable questions and 14 traps. At run time each scenario gets the
sessions of 2 other scenarios as filler, about 90 turns per question.

## Before (default config)

| | |
|---|---|
| All evidence turns served (top 10) | 2 of 39 |
| Share of evidence turns served | 54.1% |
| Served per question: assistant turns / other people's turns | 2.67 / 3.56 |

Answers (gpt-4o-mini, judged with MemoryBench's preference judge):

| Context | MemoryBench answer prompt | App-style prompt |
|---|---:|---:|
| Recallic's top 10 | 14 / 39 (21 "I don't know") | 29 / 39 |
| Exactly the evidence turns | 15 / 39 (20 "I don't know") | 36 / 39 |

Under MemoryBench's prompt ("answer ONLY from the context"), perfect evidence adds 1 answer. The model will not
recommend things the memories don't name. With a prompt that lets it suggest (`preference_answers.assistant_prompt`),
perfect evidence is worth 7 answers. Files: `dev_before.json`, `dev_evidence_ceiling.json`,
`dev_assistant_recallic.json`, `dev_assistant_evidence.json`.

## The lift (`recall.preferences`, built 6 Dec, OFF by default)

For a recommendation question, the person's own like/dislike statements among the first 20 ranked candidates move to
the front: at most 6, only those at least 0.75 as close in meaning to the question as the closest candidate, never
the assistant's turns. There is no new search. The question detector fires on 0 of LoCoMo's 1,986 questions, so
LoCoMo is unchanged by construction. It caught all 53 questions of this set.

Window, slots and floor were chosen on this set (`dev_lift_w*.json`).

| Setting (window/slots/floor) | All evidence served (of 39) | Evidence share |
|---|---:|---:|
| off | 2 | 54.1% |
| 20 / 4 / none | 7 | 63.2% |
| 20 / 6 / none | 10 | 66.0% |
| 20 / 6 / 0.80 | 10 | 66.1% |
| **20 / 6 / 0.75, final detector** (`dev_lift_final.json`) | **13** | **68.1%** |

Answers with the lift (20/6/0.75, before the final detector widening): app-style prompt 29 -> 30 of 39, MemoryBench
prompt 14 -> 15 (`dev_lift_answers_*.json`). This is within noise on 39 questions. The lift serves more of the
evidence, but the judge already accepts partial evidence.

**Short one-line chats (`eval/data/dev/aggregation`, same code, lift off -> on):** preference all evidence served
26 -> 24 of 49, traps declined 11 -> 10 of 17. Counting, time-between and ordering are identical
(`aggregation_dev_off.json`, `aggregation_dev_lift.json`). In 14-message chats almost every message is a like, so
the lift can push a differently worded one out of the top 10.

**Decision:** off by default. It adds a wrong answer on a trap, and every value was chosen on dev. Next is one run
on a fresh preference-chat batch written without sight of this work, lift off and on, then decide.
