# "As of" questions and change verbs (prototype, 3 Dec 2026)

Config: `recall.as_of.enabled` and `memory.facts.change_verbs`. **On by default since 3 Dec 2026 (owner's decision)**;
`config.yaml` now equals the tested `.phase6_data/cfg_asof.yaml`. No LLM.

- `backend/brain/features/as_of.py`: finds the time a question asks about ("in 2024", "in March 2023", "as of mid
  2024", "before Zoho", "used to", "my previous manager") and when a memory's fact began ("Since March I've been
  living in Lisbon" said in June counts from March: valid time).
- `truth_engine.py`: per fact, keeps the value true at that time instead of the newest.
- `recall_engine.py`: the reader reads the question without its time phrase; among the user's own confident
  answers stated up to that time, the latest wins (also for facts no rule knows: cars, gyms, phones).
- `facts.py`: change verbs as facts ("joined Zoho", "got a job at Swiggy", "now at Razorpay", "we relocated to
  Chennai", "I'm based in Kolkata"); a company/city must be capitalised ("joined a gym" yields nothing).

## Data

Written by separate agents that did not see the rules: `eval/data/dev/as_of` (dev, 38 questions; tuning),
`eval/data/fresh/as_of/scenarios.jsonl` (held out 1, 35 questions) and `scenarios2.jsonl` (held out 2, 60
questions, a third with start dates in the text). Groups: as_of, current, unchanged, no_record, other_person.
`eval/as_of_eval.py` scores correct / wrong / declined (a decline is correct when nothing is on record).

## Results (correct / wrong / declined)

| Set | Default config | As-of + change verbs |
|---|---|---|
| Dev, 38 (final version, `dev_cfg_asof_v3.json`) | 15 / 7 / 16 | 32 / 4 / 2 |
| Held out 1, 35, run once (`test_*`) | 12 / 4 / 19 | 25 / 5 / 5 |
| Held out 2, 60, run once (`test2_*`) | 24 / 11 / 25 | 48 / 11 / 1 |

Held out 1 was run before valid time and before the "quit X" rules were removed; held out 2 before the "quit X"
rules were removed (see below). Neither was re-run after a change.

Held out 1, new wrong answers: "Since March I've been living in Lisbon" counted from the day it was said (fixed
afterwards by valid time, checked only on held out 2); "Daniel and I split up" / "Marco and I are moving in
together" not recognised as a change of partner. Held out 2: 4 wrong answers fixed, 4 new: "quit Neon Harbor, now
drumming for Velvet Monsoon" (a "quit X" rule turned the message into a negation and hid the new band; those rules
were then removed: dev 32/3/3 -> 32/4/2, one question that had declined by accident now answers the older
employer), "been going to Anytime Fitness since June" (no "I", so not treated as about the user), "moved to the
search team in July" ("in July" is not read as a start date), one place-of-study the reader did not accept.

## Regressions

| | Default | As-of + change verbs |
|---|---|---|
| Own update scenarios, dev 39 (`updates_dev_*_final.json`, final code) | 33 correct, 0 wrong, 5 declined | identical |
| LoCoMo dev (`locomo_dev_asof.json` vs `ranking/locomo_dev_c100.json`) | recall@10 0.673; wrongly declined 33/762; trick declined 69/237 | 0.673; 31/762; 67/237 |
| LongMemEval, 100 mixed questions (`../split/lme_s5_*`) | recall@10 0.785; 9/94; 2/6 | identical |

## Final version (v4, 16:00): first-person questions only

LoCoMo showed a side effect: 140 of 1,986 LoCoMo questions triggered as-of, and dev / test answered 2 / 3 more
trick questions. Separating the halves (`locomo_dev_asof_only.json`, `dev_asof_only.json`) showed it came from the
recall side, not the change verbs. Three parse fixes from the dev questions: "use to" only as "did ... use to" /
"used to" ("What mediums does Nate use to play games?" is present tense); "before August 11, 2023" is a time limit,
not a thing called August; and only first-person questions ("What did Mel paint in July 2023?" is an event about
someone else, not the user's state — the same restriction as the existing "now" rule). Now 2 LoCoMo questions trigger.

| | Default | Final as-of + change verbs |
|---|---|---|
| As-of dev 38 (`dev_cfg_asof_v4.json`) | 15 / 7 / 16 | 32 / 4 / 2 (unchanged by the fix) |
| LoCoMo dev (`locomo_dev_asof_v4.json`) | 33/762 wrongly declined, trick 69/237 | identical |
| LoCoMo test, held out (`locomo_test_asof_v4.json`) | 33/778, trick 60/209 | 34/778, trick 60/209 |

The LoCoMo test split was run twice for this idea: once for the first version (`locomo_test_asof.json`: 31/778,
trick 57/209) and once to confirm this one. The two as-of held-out sets were not re-run after the fix (all their
questions are first person; the dev set did not change).

Final version on the as-of held-out sets (a second run of each, after the first run of the earlier version above):

| Set | Default | First version | Final version |
|---|---|---|---|
| Held out 1, 35 (`test_cfg_asof_v4.json`) | 12 / 4 / 19 | 25 / 5 / 5 | 27 / 4 / 4 |
| Held out 2, 60 (`test2_cfg_asof_v4.json`) | 24 / 11 / 25 | 48 / 11 / 1 | 49 / 10 / 1 |

Correct answers more than double on both, with no more wrong answers than the default (4 vs 4, 10 vs 11).

## Fix after packaging (v5, 3 Dec evening): "worked at" and past-tense jobs

Found while testing the `recallic-engine` package: "I worked at Infosys for three years" then "I joined Zoho last week!"
still answered "Where do I work?" with Infosys (the old default did too). Three changes, all under
`memory.facts.change_verbs`:

- "I've been working at X" is an employer fact (the present job); "I worked at X" stays past, not a fact.
- a change verb whose value is the reader's answer ("joined Zoho" read as "Zoho") counts as a stated change, so it can
  replace an earlier answer however unsure the reader is (`facts.change_values`);
- for "now" questions, an answer the memory gives in the past tense ("I worked at Starbucks in college", "we used to
  live in Delhi") loses to one given in the present; alone it is read as before (`facts.says_in_past`).

Seven hand-written cases (written for this fix, so not evidence): old default 2/7, this afternoon 2/7, v5 7/7
(`tests/test_as_of.py` covers the rules). Dev runs with the default config, all identical to v4:

| | v4 (this afternoon) | v5 |
|---|---|---|
| As-of dev, 38 (`dev_v5.json`) | 32 / 4 / 2 | 32 / 4 / 2 |
| Own update scenarios, 39 (`updates_dev_v5.json`) | 33 correct, 0 wrong, 5 declined | identical |
| LoCoMo dev (`locomo_dev_v5.json`) | recall@10 0.673; 33/762; trick 69/237 | identical (every number) |
| LongMemEval 100, fresh store (`lme_s5_v5.json`) | 0.785; 9/94; 2/6 | identical |

The held-out as-of sets were not run for this fix: their next run is the Recallic vs Mem0 vs Zep comparison.
