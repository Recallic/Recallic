# As-of start dates, round 2: held-out set 9

The phrasings set 8 found that the start-date rules missed (`../future_starts/README.md`):
- **Forward:** "start date is May 2nd", "kicks in on the 1st of April", "about three months from now", "delivery in
  roughly 6 months", "from the first day of next quarter", "end of next month", "not until next September".
- **Backward:** "three months ago", "back in December", "since last March", "6 months at X already", "two years since
  I left X".

Code: `backend/brain/features/as_of.py`.
- Forward phrasings sit under `future_starts`, which is ON by default, so they change the default.
- Backward phrasings sit under `relative_starts`, which is OFF.
- "was gonna / were gonna" now counts as a cancelled plan.

## Held-out set 9 (written before scoring, 9 Dec 2026)

`eval/data/fresh/as_of/scenarios9.jsonl`: 44 scenarios, 83 questions. Its sha256 is
`8a744d587675a4d10cbac3743d39d0434b060c0268816967bd61293a42849055`.

A separate agent wrote it from a brief that described only the task. It saw no code, rules, dev data or results. The
brief named the phrasing families set 8 had exposed, as examples of what to vary, so set 9 tests whether the fixes hold
on new wordings and new contexts, not on unseen families.

I have not opened it. It is scored once, Recallic alone, no LLM, in three runs:
- **old:** the code before this change, with today's defaults (future_starts ON, relative_starts OFF).
- **new:** the new code, same defaults.
- **new + relative:** the new code with relative_starts ON.

**Decision rule, fixed before the run:**
1. **The new forward rules stay** only if *new* has more correct answers than *old* and no more wrong answers, both on
   the whole set and on the groups future_start, gap_now, cancelled and control together. Otherwise the forward
   changes are reverted.
2. **relative_starts turns ON by default** only if *new + relative* has more correct answers than *new* and no more
   wrong answers, both on the whole set and on the groups relative_back and control together. Otherwise it stays OFF.
3. Each result is reported as it is, including a loss. Wrong answers count against a change; declines do not.
4. After this run, set 9 is development data.

## Development before the run (`../set9_dev/default`, `../set9_dev/rel_on`)

**new code, default settings, against the earlier baselines:**
- Set 8, now development data: 38 / 13 / 10 / 1 -> 42 / 9 / 10 / 1.
- As-of sets 2-7 and dev2: identical, 0 questions changed.
- Update scenarios and Gemini upd1-8: identical.
- LoCoMo dev: identical (recall@10 0.7854, 33/760 wrongly declined, 69/237 traps declined). Median latency 461 ms;
  the old baseline run had 561.

**new code with relative_starts ON:**
- Set 8: 47 / 6 / 8 / 1.
- New dev set `eval/data/dev/as_of/scenarios_future2.jsonl` (14 scenarios, mostly traps): 14 / 5 / 3 / 4 with the
  default settings, 17 / 4 / 1 / 4 with relative_starts ON.
- Set 2: one wrong became a decline.
- Two known new wrong answers, both from a message that names the old and the new value and is backdated as a whole:
  - set 7 `porto_three_years_ago` ("moved to Porto 3 years ago... lived in Lisbon before");
  - dev `f2_trap_two_jobs_years` ("Started at Infosys in 2016, then moved to TCS in 2021": 2018 -> TCS).
- The remaining dev misses are the reader, not dates. For example, "we move to Dublin roughly four months from now"
  gets the right start date, but the reader's margin for it (-4.3) is below its threshold, so the older memory answers.

(As in the earlier runs, the dev and fresh `scenarios.jsonl` share a result file name, so only the fresh one is
compared.)

## Result: run once, 9 Dec 2026 12:41 IST (`old.json`, `new.json`, `new_relative.json`)

| Group (n) | old | new | new + relative |
|---|---|---|---|
| future_start (24) | 5 / 6 / 13 / 0 | 6 / 5 / 13 / 0 | 6 / 5 / 13 / 0 |
| relative_back (20) | 3 / 1 / 14 / 2 | 3 / 1 / 14 / 2 | 8 / 0 / 11 / 1 |
| gap_now (12) | 8 / 0 / 2 / 2 | same | same |
| cancelled (8) | 2 / 0 / 6 / 0 | same | same |
| control (10) | 8 / 0 / 2 / 0 | same | same |
| no_record (4) | 4 / 0 / 0 / 0 | same | same |
| other_person (5) | 3 / 0 / 2 / 0 | same | same |
| **all (83)** | **33 / 7 / 39 / 4** | **34 / 6 / 39 / 4** | **39 / 5 / 36 / 3** |

(correct / wrong / declined / other)

Questions that changed. Nothing got worse in either step:
- **old -> new:** `fs_title_next_quarter`, mid-June 2021: wrong -> correct.
- **new -> new + relative:** 5 got better:
  - `rb_since_last_april_gym`: wrong -> correct;
  - `rb_phone_back_in_october`, `rb_city_months_ago`, `rb_back_in_july_bank`: declined -> correct;
  - `rb_in_march_team`: other -> correct.

**Under the rule:**
1. **Forward rules:** +1 correct and -1 wrong, on the whole set and on the four groups. **They stay.**
2. **relative_starts:** +5 correct and -1 wrong on the whole set. In relative_back + control it went from 11 correct
   / 1 wrong to 16 / 0. **It passes the rule to be ON by default.**
3. Still far from solved: 39 of 83 questions are declined (13 of 24 in future_start), and 5 are wrong. Most remaining
   misses are the reader: low margins on "we move to X" style messages, and picking the old name when the new message
   mentions both.

Set 9 is development data from now on.

**Decision (9 Dec 2026, owner):** relative_starts ON by default (config.yaml).
