# Facts that change over time: Recallic vs Mem0 vs Zep's Graphiti (3 Dec 2026)

Protocol: `eval/mem0_comparison/PROTOCOL.md` amendment 9 (written before the run). Each system run once.
95 questions from the two held-out as-of sets (72 scenarios, 154 dated messages about jobs, homes, managers, gyms
that change). The same gpt-4o-mini answer prompt for all; scored by the sets' own rules (no LLM judge).
Raw files: `recallic.json`, `mem0.json`, `graphiti.json`, `answers.json`, `report.json`.

| System (95 questions) | Correct | **Wrong** | Declined | as of a past time (32) | now (15) | unchanged (14) | nothing on record (15) | other person (19) |
|---|---|---|---|---|---|---|---|---|
| Recallic + the AI | 46 | **1** | 48 | 12 | 10 | 0 | 15 | 9 |
| Mem0 + the AI | 49 | **5** | 41 | 9 | 13 | 3 | 15 | 9 |
| Zep's Graphiti + the AI | **64** | **3** | 28 | **16** | 11 | 10 | 15 | 12 |
| Recallic alone (no AI) | 76 | **14** | 5 | 23 | 7 | 14 | 15 | 17 |

(Per held-out set: `RESULTS_table.md`.) "Recallic alone" equals the 3 Dec final as-of numbers (27/4/4 + 49/10/1).

| Cost and speed | Recallic | Mem0 | Graphiti |
|---|---|---|---|
| LLM spend to store 154 messages | $0 (0 calls) | $0.20 (461 calls) | $0.14 (1,210 calls) |
| Median time to store one message | 11 ms | 2.0 s | 8.0 s |
| Median time to recall | 24 ms | 276 ms | 272 ms |

Total OpenAI spend for this comparison: $0.35 (cap $3).

## Reading

- **Graphiti + the AI answers the most (64 of 95) with 3 wrong.** This is Zep's home ground: every fact is stored with
  a validity range ("lives in Mysuru, valid from 2022-04-03 to present"), which tells the answer model both when a
  fact began and that it still holds.
- **Recallic + the AI gives the fewest wrong answers (1) but declines the most (48).** The answer model sees
  `[2022-04-03] I live in Mysuru` and, asked "Where was I living in March 2025?", will not assume a 2022 statement
  still holds: every "unchanged" question (0 of 14) and many "as of" questions are declined. Recallic's own reader
  answers all 14 unchanged questions, so the memories are found; what is missing is telling the answer model that
  nothing replaced them. Recallic knows this (its truth engine keeps the newest value per fact), it just does not say it
  in the result. That is the clear next improvement (to be measured separately, not on these sets).
- **Mem0 + the AI** is best on "now" questions (13 of 15) but answers past-time questions worst (9 of 32) and gives
  the most wrong answers (5): Mem0 rewrites memories and drops the dates.
- **Recallic alone** answers the most (76) but with 14 wrong: its small extractive reader is not an answer writer
  (as on LoCoMo).
- **Cost and speed:** Recallic stores with no LLM calls and is 180-700x faster to store and ~11x faster to recall.

Who has seen the data: Recallic was run on both sets twice before (3 Dec) and its rules were not tuned on them; Mem0
and Graphiti never. Graphiti is Zep's open-source engine (graphiti-core 0.32.1), not the Zep Cloud service.
