# Facts that change over time, fresh set 4: Recallic vs Mem0 vs Zep's Graphiti (3 Dec 2026, 21:16)

Protocol: `eval/mem0_comparison/PROTOCOL.md` amendments 9-11, written before this run. Data:
`eval/data/fresh/as_of/scenarios4.jsonl` (60 scenarios, 178 messages, 71 questions), written by a separate agent that
saw no code or other data; not looked at before the run. Each system run once, fresh storage, gpt-4o-mini answers
(temperature 0), scored by the set's own rules. OpenAI spend $0.41 (benchmark data only).

Recallic for an AI (amendment 11): `keep_on_decline=true` and the context line "(Each memory is dated. A fact stays
true until a later memory changes it.)". Combo (amendment 10): the AI's answer; on "I don't know", Recallic's own
checked answer if its reader's margin >= 0 (no extra LLM call).

| System (71 questions) | Correct | **Wrong** | Declined | past time (24) | now (13) | unchanged (13) | nothing on record (10) | other person (11) |
|---|---|---|---|---|---|---|---|---|
| **Recallic combo** | **61** | 2 | 8 | **17** | 11 | 12 | 10 | 11 |
| Recallic + the AI | 53 | 1 | 17 | 12 | 11 | 9 | 10 | 11 |
| Mem0 + the AI | 51 | **0** | 20 | 8 | 11 | 12 | 10 | 10 |
| Zep's Graphiti + the AI | 50 | 3 | 18 | 13 | 11 | 10 | 8 | 8 |
| Recallic alone (no AI) | 53 | 8 | 9 | 17 | 10 | 10 | 8 | 8 |

**Check: the same validity line for all three** (`same_line/`; is the line just a better prompt?): Recallic combo
62 / 1 / 8, Mem0 + the AI 56 / 0 / 15, Recallic + the AI 53 / 0 / 18, Graphiti + the AI 49 / 5 / 17. The line helps
Mem0 too (51 -> 56); the combo still leads by 6. (Recallic + the AI differs by one answer between the two runs with
identical prompts: gpt-4o-mini is not fully deterministic at temperature 0.)

| Cost and speed | Recallic | Mem0 | Graphiti |
|---|---|---|---|
| LLM spend to store 178 messages | $0 | $0.23 | $0.16 |
| Median time to store one message | 11 ms | 2.1 s | 7.8 s |
| Median time to recall | 28 ms | 265 ms | 275 ms |

## Reading

- **The Recallic combo answers the most: 61 of 71 (86%)**, against Mem0 51 and Graphiti 50, and 62 vs 56 / 49 when
  all three get the same validity line. It leads on past-time questions (17 of 24 vs 8 and 13).
- **Wrong answers: Mem0 0, Recallic + the AI 1, Recallic combo 2, Graphiti 3.** Both combo errors come from Recallic's
  own reader on a past-time question (phone in mid 2022, car in 2024).
- Recallic + the AI alone (no combo) now answers as many as Mem0 or more (53 vs 51) with 1 wrong.
- Fixed on dev before this run: memories even on a decline, the validity line; the combo rule unchanged since
  amendment 10. Previous fresh set (3, amendment 10, without those fixes): combo 48 / 1, Mem0 52 / 2, Graphiti 48 / 5.
- Recallic makes no LLM calls to store: about 190-700x faster per message and about 10x faster to recall.
- 71 questions is a small set: a lead of 10 is meaningful, a difference of 1-2 wrong answers is not.
