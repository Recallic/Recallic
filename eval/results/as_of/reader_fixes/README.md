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

**Regressions, first pass** (`regress/`): Fix A changed nothing outside its own cases; as-of sets 1-8, dev sets,
update sets and LoCoMo dev identical. Fix B added 2 wrong answers:
- fresh set 1 `asof_job_stripe_plaid_brex_same_year`: "Left Stripe for Plaid, start date is next week" was read as
  "Left Stripe", the old value. Guard added: a dated change cannot answer with a value an earlier message named
  (`names_earlier_value`).
- set 4 `asof_manager_fatima_tomasz_hard`: "Who was my manager in early 2023?" was read as all of 2023, so a July 2023
  reorg counted. Fixed in the question reading (under Fix A's switch): "early <year>" ends in April, "mid <year>" in
  June, "late <year>" at the end of the year.

**Regressions, second pass** (`regress2/`, after both changes): every as-of set (1-9, dev, dev2, future, future2,
relative questions) with Fix A only is identical to the 9 Dec baseline. With Fix A + B, 12 answers change, all to
correct (9 wrong, 2 other, 1 declined), none worse:

| Set | Fix A | Fix A + B |
|---|---|---|
| fresh set 1 (35) | 27 / 4 / 4 / 0 | 28 / 4 / 3 / 0 |
| set 6 | 53 / 6 / 23 / 8 | 54 / 5 / 23 / 8 |
| set 8 (62) | 47 / 6 / 8 / 1 | 48 / 5 / 8 / 1 |
| set 9 (83) | 44 / 5 / 31 / 3 | 48 / 1 / 31 / 3 |
| dev future (29) | 22 / 3 / 2 / 2 | 23 / 2 / 2 / 2 |
| dev future2 (26) | 17 / 4 / 1 / 4 | 21 / 3 / 1 / 1 |
| sets 2, 3, 4, 5, 7, dev, dev2, relative questions | | identical |

Update scenarios, Gemini upd1-8 and LoCoMo dev (999 q) with both fixes: identical to the 9 Dec baseline (LoCoMo
recall@10 0.7854, 642/760 with evidence served).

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

## Result: set 10, run once, 10 Dec 2026 01:03 IST (`set10/old.json`, `set10/a.json`, `set10/a_b.json`)

Correct / wrong / declined / other, Recallic alone, no LLM.

| Group (questions) | old | Fix A | Fix A + B |
|---|---|---|---|
| future_start (20) | 6 / 9 / 5 / 0 | 10 / 9 / 1 / 0 | 12 / 6 / 1 / 1 |
| relative_back (16) | 4 / 6 / 6 / 0 | 10 / 4 / 2 / 0 | 10 / 4 / 2 / 0 |
| two_values (8) | 1 / 2 / 5 / 0 | 1 / 2 / 5 / 0 | 1 / 2 / 5 / 0 |
| gap_now (8) | 6 / 0 / 1 / 1 | 6 / 0 / 1 / 1 | 6 / 0 / 1 / 1 |
| cancelled (8) | 2 / 1 / 5 / 0 | 5 / 2 / 1 / 0 | 5 / 2 / 1 / 0 |
| control (10) | 4 / 0 / 6 / 0 | 7 / 0 / 2 / 1 | 7 / 0 / 2 / 1 |
| other_person (6) | 3 / 0 / 3 / 0 | 4 / 0 / 2 / 0 | 4 / 0 / 2 / 0 |
| no_record (3) | 3 / 0 / 0 / 0 | 3 / 0 / 0 / 0 | 3 / 0 / 0 / 0 |
| **all except correction (79)** | **29 / 18** | **46 / 17** | **48 / 14** |
| correction (12, reported separately) | 3 / 5 / 4 / 0 | 2 / 10 / 0 / 0 | 2 / 10 / 0 / 0 |
| all (91) | 32 / 23 / 35 / 1 | 48 / 27 / 14 / 2 | 50 / 24 / 14 / 3 |

**The rule, applied:**
1. Fix A: 29 -> 46 correct, 18 -> 17 wrong (correction group excluded). It passes: **stays ON**.
2. Fix B: 46 -> 48 correct, 17 -> 14 wrong on the set; control + other_person + cancelled 16 / 2 -> 16 / 2, no more
   wrong. It passes: **turned ON** by default on 10 Dec 2026 (owner's decision).

**What the rule does not show: corrections.** No rule handles a correction ("I said Kestrel, typo, it's Kessel"), and
Recallic answers the mistaken value: 10 of 12 correction questions are wrong with Fix A. Before Fix A, 4 of those were
declines, because their "on <date>" question was not read as a time at all; Fix A reads the date and the mistaken value
then answers. So counting every group, Fix A adds 4 wrong answers (23 -> 27), all in the correction group. Fix B does
not change the correction group.

Cancelled group, Fix A: one new wrong ("What car did I have on 1 December 2018?" -> peugeot 208): the same date reading
exposing a cancelled purchase, which was a decline before.

**After this run, set 10 is development data.** Next: correction handling (a later message saying an earlier one was a
mistake replaces it from the start, not from the day it was said), built on set 10's correction group and checked on a
new held-out set.
