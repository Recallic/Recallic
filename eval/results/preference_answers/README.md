# Preference questions: is the gap in memory or in the answer? (2026-12-06)

MemoryBench (LongMemEval-S, `eval/results/memorybench/longmemeval-s-2026-12-06`) found the answering session for 97%
of preference questions, but only 10 of 30 answers were judged right. `eval/preference_answers.py` asks the 49
answerable preference questions of our own dev set (`eval/data/dev/aggregation/scenarios.jsonl`, synthetic) the
way MemoryBench does (its default answer prompt and preference judge, verbatim; gpt-4o-mini, temperature 0), each
from three contexts. Rubric: one fixed template built from the answer key, written before the run.

| Context given to the answering model | Right (of 49) | Answered "I don't know" |
|---|---:|---:|
| Recallic's top 10 (keep_on_decline) | 26 | 15 |
| Exactly the evidence messages | 33 | 15 |
| Every message of the chat | 28 | 14 |

File: `dev_before.json` (every answer and verdict). OpenAI cache: `openai_cache.jsonl`.

## Reading

- **About a third of the questions fail even with perfect evidence**, mostly as "I don't know": the prompt says to
  answer "ONLY" from the context, and the context holds the user's tastes but no names of podcasts, books or places
  to recommend. That is the harness's prompt and model, the same for every memory system. In the LongMemEval run,
  10 of the 20 wrong preference answers were "I don't know" (counted from the published report; nothing was changed
  because of it).
- **Recallic's own share on dev:** 9 questions right with perfect evidence and wrong with Recallic's top 10, 2 the
  other way. In 4 of the 9, all evidence was served (the extra messages changed the answer); in 5, a preference
  statement ranked below other messages of the same chat ("i love games that are cooperative" for "any board game
  suggestion"). All evidence was served for 26 of 49.
- These dev chats are short (14-18 one-line messages, user only). LongMemEval's are long sessions with assistant turns,
  which is where the earlier preference sweep failed. A ranking change needs a dev set closer to that before it is
  worth a held-out check.
