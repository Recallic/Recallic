# As-of reader fixes A and B, and held-out set 10 (10 Dec 2026)

From the diagnosis in `../reader_diagnosis/README.md` (79 non-correct as-of answers sorted by cause).

## The two fixes

**Fix A: full dates in questions** (`recall.as_of.date_questions`, ON by default): "on 20 May 2022", "on May 20th,
2022", "on the 3rd of June 2021", "as of May 20, 2022" are read as the end of that day. Before, they were read as no
time at all. Code: `backend/brain/features/as_of.py` (`parse`, form `day`).

**Fix B: a dated change replaces the earlier value** (`recall.as_of.dated_changes`, OFF until set 10 decides). In an
as-of answer, a later memory may answer even when the reader's margin is below its threshold, if all of these hold:
- it counts by the asked time;
- the message itself dates a change (a forward or backward start rule, or "since <month>"), or states a change
  (`states_change` / `change_values`);
- it is about the user, not someone else's (`someone_elses`), and names no relative or friend the question does not
  ask about ("my wife Mireille starts at Holloway next month" does not answer "Where was I working?");
- it does not say nothing changed ("same role", "same company");
- it is not a plan cancelled before it began ("amsterdam transfer got cancelled" said between the plan and its start).

Code: `backend/brain/memory/recall_engine.py` (`_best_answer`, as-of branch), helpers `dated_change`,
`change_for_user` and `cancelled_before_start` in `as_of.py`.

## Development (the five diagnosis sets, all development data)

Correct / wrong / declined / other. Recallic alone, no LLM.

| Set | Before (9 Dec defaults) | Fix A | Fix A + B |
|---|---|---|---|
| set 8 (62) | 47 / 6 / 8 / 1 | 47 / 6 / 8 / 1 | 48 / 5 / 8 / 1 |
| set 9 (83) | 39 / 5 / 36 / 3 | 44 / 5 / 31 / 3 | 48 / 1 / 31 / 3 |
| dev `scenarios_future` (29) | | 22 / 3 / 2 / 2 | 23 / 2 / 2 / 2 |
| dev `scenarios_future2` (26) | | 17 / 4 / 1 / 4 | 21 / 3 / 1 / 1 |
| dev `scenarios_relative_q` (8) | | 4 / 0 / 1 / 3 | 4 / 0 / 1 / 3 |

Files: `a_only/`, `a_b2/` (final), `a_b/` (Fix B before the two guards below).

The first version of Fix B (`a_b/`) also turned 5 correct answers into other values: someone else's change ("my wife
Mireille starts at...", "my friend mateo switched to android...") and messages saying nothing changed ("contract
renews from april, same role", "office moves to the new building... same company"). The relative/friend and
"same <thing>" guards were added for these (developed on these sets, so they are not evidence). With them, Fix B
changes 10 answers on these sets, all to correct: 7 wrong -> correct, 3 other -> correct, none worse.

The diagnosis estimated 16 of its 46 "reader margin below threshold" cases; 10 changed. Declines are unchanged: when
no memory passes the reader's threshold at all, the recall abstains before the answer is chosen, and Fix B does not
touch that.

Regressions (as-of sets 1-9, dev sets, update sets, LoCoMo dev): `regress/a_only`, `regress/a_b`; results below.

## Held-out set 10 (written before scoring)

`eval/data/fresh/as_of/scenarios10.jsonl` (48 scenarios, 91 questions, 12 of them in the correction group; sha256
`53be0491fc7784d77a7cf9375d7278d1b1901e0f2d0f2b9a1fbb4e0a39b1570f`), written by a separate agent from a brief that described only the task. It
saw no code, rules, dev data or results. Groups: future_start, relative_back, correction, two_values, gap_now,
cancelled, control, other_person, no_record. About half of its past-date questions name a full day.

The correction group was added after a reader asked about corrections ("I said Plaid, it was Brex all along"). No rule
handles corrections today, so that group is scored and reported separately and does not count in the decision.

Scored once, Recallic alone, no LLM, in three runs:
- **old:** both fixes off (`date_questions: false`, `dated_changes: false`), otherwise today's defaults.
- **A:** today's defaults (Fix A on, Fix B off).
- **A + B:** Fix B on as well.

**Decision rule, fixed before the run** (correction group excluded from the counts):
1. **Fix A stays ON** only if *A* has more correct answers than *old* and no more wrong answers on the set. Otherwise
   it is turned off.
2. **Fix B turns ON by default** only if *A + B* has more correct answers than *A* and no more wrong answers, both on
   the whole set and on the groups control, other_person and cancelled together. Otherwise it stays OFF.
3. Each result is reported as it is, including a loss. Wrong answers count against a change; declines do not.
4. After this run, set 10 is development data.
