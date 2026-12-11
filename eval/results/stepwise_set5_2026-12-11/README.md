# What is question splitting worth? Stepwise recall by the caller's agent, fresh set 5 (11 Dec 2026)

DEV data (set 5 was diagnosed before this run). Script: eval/memoryagentbench/stepwise_agent.py. Recallic config as
shipped (recall.chain off; Recallic makes no LLM call). Answer model in both arms: Gemini free tier
(bench.llm default, temperature 0). Scoring: the benchmark's substring match; "unknown" = declined.

- single: one recall of the question as asked, top 10 memories, the benchmark's prompt (which does not allow "unknown").
- stepwise: the agent may recall up to 4 times, one simple question per step, then answers or says "unknown".

**Partial: 110 of 120 multi-hop questions; the free tier's daily request limit stopped the run. The 60 single-hop
questions were not run.** Finish with the same command after the quota resets (answers are cached).

| Multi-hop, first 110 | correct | wrong | declined |
|---|---|---|---|
| single recall | 19 | 91 | 0 |
| stepwise | 61 | 27 | 22 |

Two-hop (70): single 19 / 51 / 0, stepwise 43 / 16 / 11. Three-hop (40): single 0 / 40 / 0, stepwise 18 / 11 / 11.
Per question: wrong -> correct 42, wrong -> declined 22; no question got worse. Recalls per question: 2.45.

Files: stepwise.json (per question: steps, answers), summary_mh.json, summary_sh.json (empty: not run).
