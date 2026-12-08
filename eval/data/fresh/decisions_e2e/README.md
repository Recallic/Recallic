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
| gemini_e2e1 | 2026-12-06 | 20-person product team at a logistics software company, Bengaluru | 25 scenarios, 60 decisions, 127 questions (25 not in the log); 3 lines of Gemini app status text above the scenarios, skipped by the scorer | `badd76173140fb540f6f5b938806f4b793137e5e3d182dd03b341740fa49d0c1` | scored once (matcher as pushed in 91601800), see below; looked at, so now **development data**; gemini_e2e2 is the next unseen batch |
| gemini_e2e2 | 2026-12-06 | same TEAM line as gemini_e2e1 (PROMPT.md unchanged), new scenarios | 25 scenarios, 131 questions (25 not in the log); 2 lines of Gemini app status text, skipped by the scorer | `8a9bb65b08d62eba2fe5b52b4e095f6912d890bd05bb5e83092c23ab3d83fbdd` | scored once (matcher after the round-3 fixes, uncommitted on 6 Dec), see below; now **development data** |
| gemini_e2e3 | 2026-12-08 | 12-person platform team at a hospital-records SaaS startup, Pune (new TEAM line, prompt otherwise unchanged) | 25 scenarios, 62 decisions, 129 questions (25 not in the log); 2 lines of Gemini app status text, skipped by the scorer; saved from the owner's paste (seen in the chat before scoring) | `3eeb8c784bf21223cdcca6069cb2c3990cb92cb9da96a67342210f2f5d17f7c8` | scored once (matcher as of 7 Dec, unchanged), see below; now **development data** |
| gemini_e2e4 | 2026-12-08 | 8-person team at a consumer payments app, Jakarta (new TEAM line, prompt otherwise unchanged) | 25 scenarios, 60 decisions, 127 questions (25 not in the log); 2 lines of Gemini app status text, skipped by the scorer; saved from the owner's paste, matcher unchanged before scoring (as committed in 193fc608) | `2541c74f7bcbbc976d47c833c2bac7d922aff4d5d670996f9338f5bcbb8a9297` | scored once, see below; now **development data** |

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

**gemini_e2e1, scored once (6 Dec):** eval/results/decisions/gemini_e2e1_{strict,loose}_2026-12-06.json

| Matcher | Correct (of 102 answerable) | Wrong | Other | Missed | Not in log correct | Trap questions answered from a decision |
|---|---|---|---|---|---|---|
| strict + guards (default) | 25 | 0 | 3 | 74 | 25 / 25 | 0 of 93,075 |
| loose tier on | 59 | 0 | 4 | 39 | 25 / 25 | 6 of 93,075 |

Findings:
- **"why X over Y" where Y is the earlier choice X replaced** (both tiers; 3-4 "other"): when X is not named in full
  ("SQS FIFO" for "Amazon SQS FIFO"), the matcher takes Y as the decision asked about and explains why Y was chosen.
  This was already in the strict tier.
- **6 trap answers, all one case:** "Where do I live?" / "Where did I live before Munich?" against the choice
  "75-minute live pairing on buggy shipment service": the loose "where ... live" pattern plus the plain word "live"
  counted as naming the choice.
- Misses: mostly free-form "what" questions ("what powers the tracking queue these days?") and typos; the calendar
  guard also blocks "why did we switch to Tuesday releases?", and the third-party guard reads team names as another
  company ("why did QA pick k6?", "why did data pick ClickHouse").

**Decision:** `recall.decisions.loose` stays **OFF** (the trap answers are wrong answers). Fixes go in on dev data
(e2e_dev + gemini_e2e1) and must be confirmed on gemini_e2e2.

**Fixes after gemini_e2e1 (6 Dec, development on e2e_dev + gemini_e2e1):**
- "why X over Y": the question is split at "over/instead of/rather than"; the decision asked about is matched on X
  only, and when Y is the choice that decision replaced the answer says so ("It replaced Y (decided ...)"). Y is
  never explained as the decision.
- Loose tier: no "where ... live" pattern; a single matched word names a choice only if it is name-like (capitalised
  in the choice, or containing a digit).
- Team names (QA, data, infra, design, ...) are not someone else's company.
- The calendar guard applies per choice: only a choice made of calendar words alone needs its numbers.
- Loose tier: "can we still ...", questions starting with "still", and category words in questions ("what search
  engine powers ...", "which tool ...") are understood.

Round 3, both sets now development data (results eval/results/decisions/{e2e_dev,gemini_e2e1_dev}_{strict,loose}_round3.json):

| Set | Matcher | Correct (answerable) | Wrong | Other | Missed | Not in log correct | Trap questions answered from a decision |
|---|---|---|---|---|---|---|---|
| e2e_dev | strict + guards (default) | 35 / 95 | 0 | 0 | 60 | 27 / 27 | 0 of 93,075 |
| e2e_dev | loose tier on | 91 / 95 | 0 | 0 | 4 | 27 / 27 | 0 of 93,075 |
| gemini_e2e1 | strict + guards (default) | 28 / 102 | 0 | 0 | 74 | 25 / 25 | 0 of 93,075 |
| gemini_e2e1 | loose tier on | 80 / 102 | 0 | 0 | 22 | 25 / 25 | 0 of 93,075 |

These are development numbers (tuned on these sets). `recall.decisions.loose` stays OFF until gemini_e2e2 (unseen,
new TEAM line only) confirms 0 wrong, 0 other and 0 trap answers.

**gemini_e2e2, scored once (6 Dec):** eval/results/decisions/gemini_e2e2_{strict,loose}_2026-12-06.json

| Matcher | Correct (of 106 answerable) | Wrong | Other | Missed | Not in log correct | Trap questions answered from a decision |
|---|---|---|---|---|---|---|
| strict + guards (default) | 38 | 0 | 0 | 68 | 25 / 25 | 0 of 93,075 |
| loose tier on | 75 | 0 | 0 | 31 | 25 / 25 | 0 of 93,075 |

The round-3 fixes hold on an unseen batch: no wrong answers, no other answers, no trap answers in either tier. Caveat:
the same team (logistics, Bengaluru) as gemini_e2e1, so this confirms new scenarios, not a new domain. All 31 loose
misses are questions whose kind or subject the matcher did not recognise (18 free-form "what ... now", 7 "what X did we
replace / drop / move away from", 5 "still ...?", 1 "why did frontend avoid X"); ordinary recall answers them as before.

**Decision (7 Dec):** `recall.decisions.loose` is **ON** by default (config.yaml), on the gemini_e2e2 result above.
The next fresh batch should change the TEAM line, to test a different kind of team.

**gemini_e2e3, scored once (8 Dec), new domain (hospital-records platform team, Pune):**
eval/results/decisions/gemini_e2e3_{strict,loose}_2026-12-08.json

| Matcher | Correct (of 104 answerable) | Wrong | Other | Missed | Not in log correct | Trap questions answered from a decision |
|---|---|---|---|---|---|---|
| strict + guards | 27 | 0 | 0 | 77 | 25 / 25 | 0 of 93,075 |
| loose tier on (the default since 7 Dec) | 69 | 1 | 0 | 34 | 25 / 25 | 2 of 93,075 |

Findings (loose tier only; strict is clean):
- **1 wrong (s13):** "which OCR engine parses scanned lab reports right now?" was answered "Scanned lab report OCR was
  Tesseract OCR from 23 Jan 2026; it is now PaddleOCR on internal GPU pod". The current choice is right, but the subject
  changed twice and the answer names the first choice as the one replaced, skipping AWS Textract.
- **2 trap answers (s18), one case:** "What mobile network am I on now?" and "Which mobile network provider do I use
  currently?" were answered with the SMS vendor "Route Mobile": the single name-like word "Mobile" in the choice counted
  as naming it.

**Decision (8 Dec):** `recall.decisions.loose` is **OFF** again (config.yaml): gemini_e2e3 broke the 0 wrong / 0 trap bar.

**Fixes after gemini_e2e3 (8 Dec, loose tier only; all four sets are now development data):**
- A word a *replaced* choice shares with its own subject ("OCR" in "Tesseract OCR", subject "scanned lab report OCR")
  no longer names that choice. The current choice may still be named that way ("viewer" in "OHIF Viewer v3"): an
  earlier version of this fix applied it to every choice and lost 3 right answers on e2e2/e3.
- A question about the asker ("am I", "do I", "my") gets a decision answer only if it names the decision's subject.
  None of the 487 team questions in e2e_dev and e1-e3 use I/me/my.
- The "what" answer that names a replaced choice now gives its end date ("was X from A until B; it is now Y").

Round 4, loose tier on (results eval/results/decisions/{e2e_dev,gemini_e2e1,gemini_e2e2,gemini_e2e3}_dev_loose_round4.json):

| Set | Correct (answerable) | Wrong | Other | Missed | Not in log correct | Trap questions answered from a decision |
|---|---|---|---|---|---|---|
| e2e_dev | 91 / 95 | 0 | 0 | 4 | 27 / 27 | 0 of 93,075 |
| gemini_e2e1 | 80 / 102 | 0 | 0 | 22 | 25 / 25 | 0 of 93,075 |
| gemini_e2e2 | 75 / 106 | 0 | 0 | 31 | 25 / 25 | 0 of 93,075 |
| gemini_e2e3 | 69 / 104 | 0 | 0 | 35 | 25 / 25 | 0 of 93,075 |

Only change against the earlier loose runs: e3's OCR question went from wrong to missed. These are development numbers.
Loose stays OFF until an unseen gemini_e2e4 (new TEAM line, saved straight to the file, not pasted anywhere first) shows
0 wrong, 0 other and 0 trap answers.

**gemini_e2e4, scored once (8 Dec), new domain (consumer payments team, Jakarta), matcher as committed in 193fc608:**
eval/results/decisions/gemini_e2e4_{strict,loose}_2026-12-08.json

| Matcher | Correct (of 102 answerable) | Wrong | Other | Missed | Not in log correct | Trap questions answered from a decision |
|---|---|---|---|---|---|---|
| strict + guards (default) | 26 | 0 | 0 | 76 | 25 / 25 | 0 of 93,075 |
| loose tier on | 64 | 0 | 0 | 38 | 25 / 25 | 0 of 93,075 |

The round-4 fixes hold on an unseen batch from a new domain: no wrong, other or trap answers in either tier.

**Decision (8 Dec):** `recall.decisions.loose` is **ON** again by default (config.yaml), on the gemini_e2e4 result above.
The next fresh batch should again change the TEAM line.
