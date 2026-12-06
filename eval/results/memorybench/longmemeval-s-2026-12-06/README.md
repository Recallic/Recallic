# Recallic on LongMemEval-S in MemoryBench (2026-12-06)

Run `recallic-lme-full`, set up as fixed in [`eval/memorybench/PROTOCOL.md`](../../../memorybench/PROTOCOL.md):
MemoryBench (Supermemory's harness) at commit `063b86bf`, its default answer prompt, judge and scoring; gpt-4o-mini
answers and judges; all 500 questions; run once. `report.json` is the harness's own report, unedited.

| | |
|---|---|
| Right answers | **306 of 500 (61.2%)** |
| Search found the answering session in the top 10 (Hit@10) | 87.4% |
| MRR / NDCG@10 | 0.645 / 0.675 |
| Context sent to the answering model | 1,895 tokens per question (mean) |
| Search time | 1,463 ms median (local server, 16 GB laptop, ingest running alongside) |

By question type:

| Type | Questions | Right | Hit@10 |
|---|---:|---:|---:|
| Single-session assistant facts | 56 | 53 (94.6%) | 100% |
| Single-session user facts | 70 | 62 (88.6%) | 93% |
| Knowledge updates | 78 | 50 (64.1%) | 90% |
| Temporal reasoning | 133 | 72 (54.1%) | 80% |
| Multi-session reasoning | 133 | 59 (44.4%) | 83% |
| Single-session preferences | 30 | 10 (33.3%) | 97% |

## How to read it

- No LLM call is made by Recallic while storing or searching; the only model calls are MemoryBench's answer and judge.
- The answering model is gpt-4o-mini, the cheapest one the harness supports. Published LongMemEval scores for other
  memory systems mostly use larger answering models and their own harnesses or prompts, so they are not comparable
  with this number. A like-for-like comparison is another provider run in this same harness with the same models.
- Where search finds the evidence but the answer is wrong (preferences: Hit@10 97%, 33% right; multi-session: 83%
  vs 44%), the gap is in what the top 10 hand to the model, not in finding the session.

## Run notes

- 7 over-long messages were stored in parts (Recallic's 20,000-character limit), and MemoryBench's resume had to be
  given the full question list after a stop; both are described in the protocol. The first resume scored only 32
  questions (15 right, `report.32-questions.json`); those 32 are part of the 500 and were not re-run.
- Before the run, a 24-question sample (`recallic-lme-test`, 15 of 24) only checked the provider worked.
  Nothing in Recallic was changed after it or after this run.
