# Facts that change over time, fresh held-out set: Recallic combo vs Mem0 vs Zep's Graphiti (3 Dec 2026)

Protocol: `eval/mem0_comparison/PROTOCOL.md` amendments 9 and 10, written before this run. Data:
`eval/data/fresh/as_of/scenarios3.jsonl` (60 scenarios, 158 messages, 68 questions), written by a separate agent that
saw no code or other data, never looked at before. Each system run once; same gpt-4o-mini answer prompt; scored by
the set's own rules. OpenAI spend $0.35.

| System (68 questions) | Correct | **Wrong** | Declined | Other | past time (23) | now (12) | unchanged (12) | nothing on record (10) | other person (11) |
|---|---|---|---|---|---|---|---|---|---|
| **Mem0 + the AI** | **52** | 2 | 14 | 0 | 14 | **10** | 9 | 10 | **9** |
| Zep's Graphiti + the AI | 48 | 5 | 14 | 1 | 12 | 9 | **10** | 9 | 8 |
| **Recallic combo** (AI, else Recallic's own answer at margin >= 0) | 48 | **1** | 19 | 0 | **15** | 8 | 7 | 10 | 8 |
| Recallic + the AI | 41 | **1** | 26 | 0 | 11 | 8 | 5 | 10 | 7 |
| Recallic alone (no AI) | 46 | 3 | 19 | 0 | **15** | 6 | 7 | 10 | 8 |

Scoring note: the rules match substrings, as pre-registered. One forbidden value is "ING" (the bank), so Mem0's
"You were work*ing* at Unilever" (a correct answer) counts as wrong. With whole-word matching: Mem0 53 / 1 / 14,
Graphiti 48 / 5 / 14 / 1, Recallic combo 48 / 1 / 19, Recallic + the AI 41 / 1 / 26, Recallic alone 46 / 3 / 19.

| Cost and speed | Recallic | Mem0 | Graphiti |
|---|---|---|---|
| LLM spend to store 158 messages | $0 (no calls) | $0.21 | $0.14 |
| Median time to store one message | 11 ms | 1.8 s | 7.7 s |
| Median time to recall | 27 ms | 276 ms | 269 ms |

## Reading

- **On this fresh set Mem0 + the AI answers the most (52-53 of 68).** The Recallic combo ties Graphiti on correct
  answers (48) with the fewest wrong answers of any AI system (1, as Recallic + the AI; Graphiti 5, Mem0 1-2).
  Differences of a few questions out of 68 are within noise.
- **The combo works as designed:** +7 correct over Recallic + the AI with no extra wrong answer, and +2 correct and
  2 fewer wrong than Recallic alone. It is best on past-time questions (15 of 23).
- **Where Recallic still loses: "now" and "unchanged" questions** (8 and 7 of 12 vs Mem0's 10 and 9). The AI declines
  when the newest memory is old ("I live in X" said in 2022, asked about now) because Recallic's results do not say
  that nothing replaced it. Next: return "still current / valid until" with each memory (measured on dev first).
- On the earlier sets (amendment 9, used four times for Recallic) the same combo scored 81 / 9 / 5 of 95 against
  Graphiti 64 / 3 and Mem0 49 / 5; this fresh set is the clean test.
- Recallic stores with no LLM calls, about 160-700x faster per message, and recalls about 10x faster.
