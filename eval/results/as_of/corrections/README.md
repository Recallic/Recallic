# Corrections in as-of answers (10 Dec 2026)

A reader asked (dev.to, 9 Dec) about corrections: "I said Plaid, it was Brex all along". Set 10 measured it:
Recallic answered the mistaken value in 10 of 12 correction questions (`../reader_fixes/README.md`).

## The rule (`recall.as_of.corrections`, OFF until held-out set 11 decides)

A correction is a later message that says an earlier one was a mistake: "typo", "autocorrect", "i misspoke",
"sorry i meant", "ignore what i said", "correction:", "wait no", "it was X all along", ", always has been".
- It corrects the latest earlier memory whose answer (the mistaken value) it names ("earlier i said Kestrel" corrects
  "i work at Kestrel Insurance").
- The corrected memory never answers, at any time.
- The correction holds from when the corrected memory began, not from the day it was said. In as-of questions it is
  kept even when it was said after the asked time (`truth_engine.resolve`), and dated from what it corrects.
- A correction whose answer is only the mistaken value ("we live in Monterrey, not guadalajara" read as
  "guadalajara") answers nothing.

Code: `backend/brain/features/as_of.py` (`says_correction`, `corrections`, `repeats_mistake`),
`backend/brain/memory/recall_engine.py` (`_best_answer`), `backend/brain/memory/truth_engine.py` (`resolve`).

## Development (set 10's correction group, 6 scenarios / 12 questions; tuned on it, so not evidence)

Correct / wrong / declined / other, Recallic alone, no LLM; `off/` today's defaults, `on/` first version, `on2/` final.

| Set | off | on (final) |
|---|---|---|
| set 10 correction group (12) | 2 / 10 / 0 / 0 | 12 / 0 / 0 / 0 |
| set 10 all (91) | 50 / 24 / 14 / 3 | 60 / 14 / 14 / 3 |
| as-of sets 1-9, dev, dev2, future, future2, relative questions | | identical |

The first version got 10 of 12. The two misses were questions dated before the correction was said: the truth engine
had already left the correction out as "said later", so it never reached the answer step. Later corrections are now
kept and dated from what they correct.

Update scenarios, Gemini upd1-8 and LoCoMo dev (999 q) with corrections on: identical to today's defaults.

## Held-out set 11 (written before scoring)

`eval/data/fresh/as_of/scenarios11.jsonl` (36 scenarios, 74 questions; sha256
`cd3ad7d4c556ecfe0060a12f2e0047ad8b3e49c93d239ab102b78bfa22a3e857`), written by a separate agent from a brief that described only the task (no
code, rules, dev data or results). Groups: correction (new wordings), real_change (changes worded like corrections),
other_fact (a correction of a different fact), someone_else (a correction about another person), lookalike ("i meant
to call you", "my bad, running late", "typo in the slides"), no_record.

Scored once, Recallic alone, no LLM: **off** (today's defaults) and **on** (corrections on).

**Decision rule, fixed before the run:**
1. **corrections turns ON by default** only if *on* has more correct answers than *off* and no more wrong answers, both
   on the whole set and on the groups real_change, other_fact, someone_else and lookalike together. Otherwise it stays
   OFF.
2. Each result is reported as it is, including a loss. Wrong answers count against a change; declines do not.
3. After this run, set 11 is development data.

## Result: set 11, run once, 10 Dec 2026 02:41 IST (`set11/off.json`, `set11/on.json`)

Correct / wrong / declined / other, Recallic alone, no LLM.

| Group (questions) | off | on |
|---|---|---|
| correction (28) | 9 / 14 / 5 / 0 | 14 / 9 / 5 / 0 |
| real_change (12) | 9 / 0 / 3 / 0 | 8 / 2 / 2 / 0 |
| other_fact (8) | 2 / 0 / 6 / 0 | 2 / 0 / 6 / 0 |
| someone_else (8) | 4 / 2 / 2 / 0 | 4 / 2 / 2 / 0 |
| lookalike (12) | 8 / 0 / 2 / 2 | 8 / 0 / 2 / 2 |
| no_record (6) | 6 / 0 / 0 / 0 | 6 / 0 / 0 / 0 |
| **all (74)** | **38 / 16 / 18 / 2** | **42 / 13 / 17 / 2** |
| traps: real_change + other_fact + someone_else + lookalike (40) | 23 / 2 | 22 / 4 |

**The rule, applied:** the whole set passes (38 -> 42 correct, 16 -> 13 wrong), but the trap groups get 2 more wrong
answers (2 -> 4). **corrections stays OFF.**

**The 2 new wrong answers** are real changes that use correction words:
- "turns out i was wrong about bogotá being forever lol, moved to Medellín last week" ("i was wrong"): read as a
  correction of Bogotá, so Medellín answered for 2020.
- "correction to my org chart notes: Hiroshi moved to the osaka office, my manager is Yuki Mori since monday"
  ("correction"): read as a correction of Hiroshi Tanaka, so Yuki Mori answered for June 2024.
A message that also states a change ("moved to ... last week", "since monday") is a change, not a correction.

**Corrections still missed (9 wrong, 5 declined of 28).** Most use wordings the rule does not know: "scratch that",
"my mistake", "brain fart", "the whole time", "i mixed up", "earlier i told you ... but", and a typo correction that
gives only the right value ("A54, typo"). The first set's correction group had 6 wordings; real people use many more.

**Next (now development data):** (1) a message that dates a change ("moved ... last week", "since monday") is not a
correction, whatever words it uses; (2) more correction wordings from set 11. Then a new held-out set 12 under the same
rule. Set 11 is development data from now on.

## v2 (10 Dec 2026, developed on sets 10 and 11)

Changes, all under `recall.as_of.corrections` (still OFF until held-out set 12 decides):
1. **A dated change is never a correction** (`as_of.is_correction`). This applies when the message dates the change itself ("moved to Medellín last week", "my manager is Yuki Mori since monday"), or when `dated_change` reads it as a start date, whatever correction words it uses. A bare "last month" does not count ("i misspoke last month, the flat is in Braga" is still a correction). The truth engine uses the same test.
2. **More wordings, from set 11:**
   - "scratch that"
   - "my mistake"
   - "brain fart"
   - "earlier i told you / wrote / mentioned"
   - "mixed up the names"
   - "it's been X the whole time"
   - a message that opens "not GTBank, Zenith" (a capitalised name)
3. **A correction's span that also holds the mistaken value** ("Bocconi but it's Politecnico") answers only the new part (`as_of.drop_mistake`).

Out of scope: a correction that never names the earlier value ("typo in what i sent last month, A54"), which is still answered with the old value, as with corrections off.

### Held-out set 12 (written before scoring)

`eval/data/fresh/as_of/scenarios12.jsonl` (36 scenarios, 71 questions; sha256
`19b347958701cdbbf3cfe716334bf94524f9ffc2075f48662986c14818bf5257`), written by a separate agent from a brief that described only the task, with no code, rules, earlier sets or results. Its sha256 is recorded below before any run. It has the same groups as set 11:
- correction: 14 scenarios, all with different wordings
- real_change: 6
- other_fact: 4
- someone_else: 4
- lookalike: 6
- no_record: 2 (3 questions)

It is scored once, Recallic alone, no LLM: **off** (today's defaults) and **on** (corrections v2 on).

**Decision rule, fixed before the run (same as set 11):**
1. **corrections turns ON by default** only if *on* has more correct answers than *off* and no more wrong answers, both on the whole set and on real_change, other_fact, someone_else and lookalike together. Otherwise it stays OFF.
2. Each result is reported as it is, including a loss. Wrong answers count against a change; declines do not.
3. After this run, set 12 is development data.

### Development result (v2; tuned on these, so not evidence)

Correct / wrong / declined / other, Recallic alone, no LLM (`v2/dev/`, `v2/off/`, `v2/on/`).

| Set | off | v2 on |
|---|---|---|
| set 10 correction group (12) | 2 / 10 / 0 / 0 | 12 / 0 / 0 / 0 |
| set 10 all (91) | 50 / 24 / 14 / 3 | 60 / 14 / 14 / 3 |
| set 11 correction group (28) | 9 / 14 / 5 / 0 | 21 / 2 / 5 / 0 |
| set 11 traps (40) | 23 / 2 | 23 / 2 |
| set 11 all (74) | 38 / 16 / 18 / 2 | 50 / 4 / 18 / 2 |

The other as-of sets (1-9, dev, dev2, future, future2, relative questions) give the same rows, answer for answer. The update scenarios, Gemini upd1-8 and LoCoMo dev (999 questions) give the same results as today's defaults (`../on2`). The only difference was LoCoMo latency, which depends on machine load. The correction check now runs once per memory, not once per pair.

### Result: set 12, run once, 10 Dec 2026 12:39 IST (`v2/set12/off.json`, `v2/set12/on.json`)

| Group (questions) | off | on |
|---|---|---|
| correction (28) | 6 / 16 / 6 / 0 | 7 / 14 / 7 / 0 |
| real_change (12) | 6 / 0 / 4 / 2 | 5 / 1 / 4 / 2 |
| other_fact (8) | 7 / 0 / 0 / 1 | 7 / 0 / 0 / 1 |
| someone_else (8) | 7 / 1 / 0 / 0 | 7 / 1 / 0 / 0 |
| lookalike (12) | 9 / 0 / 3 / 0 | 9 / 0 / 3 / 0 |
| no_record (3) | 3 / 0 / 0 / 0 | 3 / 0 / 0 / 0 |
| **all (71)** | **38 / 17 / 13 / 3** | **38 / 16 / 14 / 3** |
| traps: real_change + other_fact + someone_else + lookalike (36) | 29 / 1 | 28 / 2 |

**The rule, applied:** the whole set does not have more correct answers (38 both times), and the traps have 1 more wrong answer. **corrections stays OFF.**

**The new wrong answer** is a real change: "correction to my notes: new manager since 1 sept is agnieszka wójcik". "since 1 sept" is a date that neither `dated_change` nor the new guard reads, so it was taken as a correction of Tomasz Nowak and answered for July.

**Why the correction group barely moved (6 -> 7 correct):** set 12's 14 corrections use 14 more wordings, and the rule knew about 3 of them. Among those it did not know:
- "i got the names backwards"
- "*mazda 6. not 3"
- "wait did i say porto??"
- "lmao just realised i told you leeds"
- "slight fix:"
- "nope it's basic-fit"
- "oops wrong name"
- "sry, his name's"
- "that's not right actually"
- "voice typing strikes again, that was supposed to say wipro"
- "what am i even saying"

The development sets went from 2 to 12 and from 9 to 21 correct, but a fresh set gained only 1. A list of wordings overfits: real people phrase corrections too many ways for it to keep up.

**Conclusion:** keep the code (it changes nothing while OFF) and stop adding wordings. The next attempt should detect a correction by structure, not wording: a later message about the same fact that names the earlier value and rejects it, with no start date of its own. Or train it as a learned label (correction vs change), using sets 10-12 as development data. Set 12 is development data from now on.
