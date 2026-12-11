# recall.chain (chained answering, no LLM): dev results, 11 Dec 2026

DEV ONLY. MemoryAgentBench fresh sets 1-4 were used to build and tune this (question-depth rule included), so these
numbers are not a public claim. A new held-out fresh set is needed first.

Arms: "current" = config as of 11 Dec evening (mark_loose + fold_duplicates on; eval/results/mark_fold_2026-12-11, arm
`on`). "chain" = the same plus `recall.chain.enabled: true`. Own answer = Recallic's extracted answer, no LLM;
correct = a gold answer is contained in it (normalised), as in mark_fold_2026-12-11/score_mab.py.

| Own answer | correct | wrong | declined | median recall |
|---|---|---|---|---|
| Multi-hop (250), current | 20 | 172 | 58 | 148 ms |
| Multi-hop (250), chain | 107 | 59 | 84 | 262 ms |
| Single-hop (350), current | 271 | 57 | 22 | 132 ms |
| Single-hop (350), chain | 271 | 57 | 22 | 131 ms |

Per question (multi-hop): wrong -> correct 76, declined -> correct 22, wrong -> declined 48, correct -> declined 8,
**correct -> wrong 3, declined -> wrong 8** (new wrong answers: mostly chains joined through a shared club or city).
Single-hop: no question changed.

Updates dev set (eval/updates_eval.py): identical. LoCoMo dev (eval/benchmarks/locomo.py --split dev): identical.
542 tests pass.

v1/ (first run, before two fixes): multi-hop 108/56/86, single-hop 261/60/29, LoCoMo answerable wrongly declined
4.3% -> 10.2%. Fixes: chains follow only stated facts (no recorded speaker, no "[date] Name:", no I/we/you), and the
depth rule no longer counts the relation asked ("serves as the capital of", "the production of", "Germany's national
sport?") as a step.

Files: mab_set{1-4}_chain/recallic_fact.json, updates_chain.json, locomo_dev_chain.json, mab_own_answer_summary.json,
run_chain.sh (scratchpad paths), score.py.

Decision: switched ON in config.yaml by the owner, 11 Dec 2026 ~20:50 IST, with the 11 new wrong answers known.
