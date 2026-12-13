# What is question splitting worth? Stepwise recall by the caller's agent, fresh set 5 (11 Dec 2026)

DEV data (set 5 was diagnosed before this run). Script: eval/memoryagentbench/stepwise_agent.py. Recallic config as
shipped (recall.chain off; Recallic makes no LLM call). Answer model in both arms: Gemini free tier
(bench.llm default, temperature 0). Scoring: the benchmark's substring match; "unknown" = declined.

- single: one recall of the question as asked, top 10 memories, the benchmark's prompt (which does not allow "unknown").
- stepwise: the agent may recall up to 4 times, one simple question per step, then answers or says "unknown".

**Complete: all 120 multi-hop questions (finished 12 Dec) and all 60 single-hop questions (13 Dec, after the free
tier's daily quota reset).**

| Set 5 | single recall: correct / wrong / declined | stepwise: correct / wrong / declined | recalls per question |
|---|---|---|---|
| Multi-hop (120) | 23 / 97 / 0 | 69 / 27 / 24 | 2.41 |
| Single-hop (60) | 36 / 24 / 0 | 49 / 6 / 5 | 1.07 |

Per question, single -> stepwise:
- Multi-hop: wrong -> correct 46, wrong -> declined 24; no question got worse.
- Single-hop: wrong -> correct 15, wrong -> declined 5, **correct -> wrong 2**.

Reading the single-hop result (looked at after the run):
- On single-hop questions the agent nearly always made one recall (1.07 per question), so stepwise recall costs almost
  nothing there.
- Most of the single-hop gain is not about splitting. The set's facts are counterfactual ("Cosmos was written by Alan
  Turing"); with one recall and the benchmark's prompt Gemini often answered from its own knowledge instead (24
  wrong), while the stepwise prompt tells it to answer from memory. Real memories are not counterfactual, so do not
  read 36 -> 49 as a gain from stepwise recall.
- The 2 new wrong answers are both changed facts where Recallic's own answer was the older value (iPad first on sale
  1999 then 1984; R.E.M. formed in Milan then Riyadh) and the agent followed it. That is a recall.supersede gap, not
  a stepwise one.

Files: stepwise.json (per question: steps, answers), summary_mh.json, summary_sh.json.
