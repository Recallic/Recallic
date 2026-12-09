# Why as-of answers still fail (diagnosis, 9 Dec 2026; no code changed)

**Cases:** 79 non-correct answers under today's defaults (future_starts and relative_starts on, engine 0.1.9):
- set 8: 15;
- set 9: 44;
- dev `scenarios_future`: 7;
- dev `scenarios_future2`: 9;
- dev `scenarios_relative_q`: 4.

Together they are 52 declined, 18 wrong and 13 other. Sets 8 and 9 are development data now.

**Method:** `reader_diag.py` replays each scenario through retrieval and records, for each case:
- the parsed question time;
- each message's start date;
- whether the memory holding the expected value comes back;
- the reader's span and margin on every memory.

`reader_diag.json` holds that per-case data and `reader_causes.json` the sorting. The automatic sort was then checked
by hand on the wrong answers.

## Causes

| Cause | Cases | What happens |
|---|---|---|
| **T. Right memory, reader margin below threshold** | 46 (10 wrong, 31 declined, 5 other) | The newer message gets the right start date, and the reader even pulls the right name out of it ("Bergen", "razorpay", "rajesh"), but scores it -4 to -14, below the -2.7 acceptance threshold. The older statement ("I live in Trondheim") scores high and wins. |
| **Q. Question time not parsed** | 9 | 8 ask "on 20 May 2022" (a full date): only "in May 2022" was understood. 1 asks about another person ("Where was Mireille working in October 2024?"), which the parser leaves alone on purpose. |
| **S. Right memory, wrong part of it** | 8 | "BFSI unit" instead of Infosys. |
| **O. Old or other value answered** | 6 | 4 from a message naming both values ("start date is May 2nd so I'm stuck at Brantwell till April" -> Brantwell). |
| **D. Start date wrong** | 4 | |
| **A. Answered without a record** | 2 | |
| **R. Right memory not retrieved** | 1 | |
| other | 3 | |

Lowering the threshold is not the fix for T. The best margin on the right memory has a median of -5.4, and only 13
of the 46 are within 2 of the threshold. The real gap is that the as-of path has no "a stated change replaces the
earlier value" exception. The "now" path has one: `states_change` / `change_values` let "I joined Zoho last week"
override "I work at Infosys" below the margin floor. In the as-of path a later memory only counts if the reader
accepts its span on its own.

## Plan (tomorrow)

**Fix A: dates in questions** ("on 20 May 2022", "on May 20, 2022", "on the 3rd of June 2021").
- Read them as that day.
- Rules only, same place as `month_year`.
- Fixes up to 8 declines.

**Fix B: a dated change replaces the earlier value in as-of answers.** In `_best_answer`'s as-of branch, a later
memory can enter the pool even when the reader's margin is below its threshold, if all of these hold:
- it counts by the asked time (`effective_time <= cutoff`);
- its own message dates the change (a start rule moved its effective time), or the reader's span is the value of a
  stated change (`change_values` / `states_change`);
- it is about the user. The other-person guard applies: "my sister ananya starts at zomato next month" must not
  answer "Where did I work?";
- a message said between the plan and its start does not cancel it. "amsterdam transfer got cancelled, staying in
  dublin" voids "transfer to amsterdam approved! takes effect 1 september". The cancel words already exist
  (`_CANCELLED`).

The latest such memory then wins, as it does for accepted answers today.

Estimate from the replayed cases (not a measurement):
- 16 of the 46 T cases become correct, 9 of them currently wrong.
- Without the two guards, 3 others become wrong: the cancelled Amsterdam transfer (2) and the sister's job (1).
  With the guards they should stay declined.

**Then:** the full regressions (as-of sets 1-9, dev sets, update sets, LoCoMo dev) and a held-out set 10 written by a
separate agent from a task-only brief, scored once under a rule fixed beforehand, same as sets 8 and 9.

**Later:** S (span choice) and O (old name inside the new message). They need the reader to know which name in a
message is the new value, which is a bigger piece of work.
