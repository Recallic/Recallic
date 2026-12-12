# recall.split: question splitter in the engine (12 Dec 2026)

Development result, not a public number. The training wordings, the update rule for step facts and the settings
were all tuned on fresh sets 1 to 5. A public claim needs a set 6 written blind.

`recall.split` (off by default; `backend/brain/features/splitter.py`, `recall_engine._split`): a 33M-parameter model
of our own marks the innermost nested phrase of a question. The reader answers that phrase from the newest stated
facts about the names in it, the answer takes the phrase's place, and the question is read again. No LLM.

## Own answer (correct / wrong / declined), splitter v3, default settings

| | Current config | recall.split on |
|---|---|---|
| Sets 1-4 multi-hop (250) | 20 / 172 / 58 | 210 / 26 / 14 |
| Sets 1-4 single-hop (350) | 271 / 57 / 22 | 271 / 57 / 22 |
| Set 5 multi-hop (120) | 4 / 86 / 30 | 93 / 19 / 8 |
| Set 5 single-hop (60) | 45 / 9 / 6 | 45 / 9 / 6 |

- No single-hop answer changes. Multi-hop: 214 wrong -> correct, 70 declined -> correct, 7 declined -> wrong,
  1 correct -> wrong, 4 correct -> declined, 7 wrong -> declined (`own_answer_summary.json`).
- Updates set and LoCoMo dev (run with splitter v2): every number identical to the current config
  (`updates_split.json`, `locomo_dev_split.json` against `../mark_fold_2026-12-11/*_on.json`).
- Median multi-hop recall 148 -> 276 ms (sets 1-4) and 157 -> 347 ms (set 5); single-hop unchanged.
- Earlier on the same sets: recall.chain 107 / 59 / 84 (sets 1-4) and 18 / 52 / 50 (set 5).

## What was tried (set 5 multi-hop, splitter v1; `variants_set5_v1.json`)

| Variant | Result |
|---|---|
| Steps answered through the normal search (`../splitter_set5_2026-12-11`) | 57 / 34 / 29 |
| Steps read from the newest stated facts about the name, one candidate | 76 / 30 / 14 |
| + same sentence with one name or number changed counts as an update | 90 / 18 / 12 |
| + two candidates per step, chain with the largest summed margin wins (default) | 92 / 19 / 9 |
| Each step asked as both "What is" and "Who is" | slightly worse (79 / 23 / 18 before the update-rule fix) |
| Model chooses "Who is" / "What is" (v2) | same as "What is" only: 92 / 19 / 9 |
| Minimum reader margin per step | no useful cut: weakest step >= 5 gives 77 correct / 13 wrong |

## The model (v3)

Phrase marking, exact / other / missed, and false marks on one-step questions (`model_val.json`, `model_dev.json`):
val_seen 1001 / 14 / 1 of 1016, 9 false of 984; val_unseen (relations never trained on) 1477 / 24 / 0 of 1501,
4 false of 499; dev_fresh 118 / 1 / 0 of 119, 0 false of 410. Weights are not in the repo.

## Found on the way

recall.supersede's loose rule treats "Oprah Winfrey was born in the year 1916." as replacing "Oprah Winfrey was born
in Cologne.", and misses updates where the changed name comes first ("Florence / London is home to the headquarters
of IKEA."). recall.split works around both for its own steps; the default rule is unchanged.
