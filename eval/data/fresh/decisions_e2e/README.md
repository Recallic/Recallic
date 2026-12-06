# Fresh end-to-end decision batches (recorded decisions, questions in plain language)

Written by Google Gemini from the task in PROMPT.md only (it never sees backend/brain/features/decisions.py, the dev
set or known misses), prompted by the project owner with one team per batch. Scenarios and labels are **unedited**.
Scored with:

    python eval/decisions_e2e_eval.py eval/results/decisions/gemini_e2e<N>.json --data eval/data/fresh/decisions_e2e/gemini_e2e<N>.jsonl

**Protocol:** each batch is scored once with the frozen matcher; after its wrong answers and misses have been looked
at it counts as development data, and changes motivated by it must be confirmed on a later batch. Wrong answers (a
decision answer with a forbidden value, the wrong yes/no, or any decision answer to a question the log cannot answer)
cost more than misses (no decision answer; ordinary recall then answers as before).

| Batch | Date | Team | Scenarios / questions | SHA-256 | Status |
|---|---|---|---|---|---|
| (none yet; gemini_e2e1 is the first unseen batch) | | | | | |

The prompt was written before the dev set and before any matcher change. Since then (same day) the matcher has a
looser second tier, `recall.decisions.loose` (OFF), and guards that apply with it off too: "who" questions, someone
else's decision, a choice made only of calendar words named without its numbers, a "still" question that names no
recorded choice or that is negated ("are we still not ...?").

Development so far (eval/data/dev/decisions/e2e_dev.jsonl, written by Claude, an edtech team; 25 scenarios, 122
questions, 27 that the log cannot answer), with `--traps` (3,723 personal-memory questions from LoCoMo and the other
eval sets asked against every scenario's log, 93,075 asks):

| Matcher | Correct | Wrong | Other | Missed | Trap questions answered from a decision | Result |
|---|---|---|---|---|---|---|
| before this work (strict tier only) | 60 | 1 | 1 | 60 | not run | eval/results/decisions/e2e_dev_baseline_2026-12-06.json |
| strict tier + guards (loose off, the default) | 62 | 0 | 0 | 60 | 0 | eval/results/decisions/e2e_dev_strict_2026-12-06.json |
| loose tier on | 118 | 0 | 0 | 4 | 0 | eval/results/decisions/e2e_dev_loose_2026-12-06.json |

The first trap run of the loose tier answered 9 of the 93,075 from a decision; every one came from "before" or
calendar-word matches ("What did John do the week before August 3?" against the choice "August 1"), which is why the
calendar and "who" guards exist. Dogfooding (6 Dec, real project decisions in the Spaces dogfood instance) found the
negated "still" case. All of this is development: the dev set and the trap questions have been looked at.
