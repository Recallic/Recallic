# Adaptive recall effort on conv-44 (development; 1 Dec 2026)

`recall.adaptive` (backend/brain/memory/recall_engine.py): a normal recall first, retried once with 20 memories and
deep recall when it declined after the answer check read its memories, or (optional) when it answered with a top
trust score below `trust_below`. A retry that declines is discarded. Run:
`locomo_bench.py --split test --conversations 1 --more-context 20 --adaptive` with limit 20, deep true,
on_decline true, trust_below null.

| conv-44 (123 answerable, 35 trick) | Right | Don't know | Wrong | Trick answered | Recall latency (median / p90) |
|---|---|---|---|---|---|
| Recallic + the AI, 10 memories | 77 | 34 | 12 | 0 | |
| Adaptive, retry on decline | 78 | 33 | 12 | 0 | 79 / 107 ms |
| Always 20 memories, deep recall (variant A) | 87 | 25 | 11 | 1 | |

Retry on decline fired on 10 questions and changed the result on 6; one more right answer. A's gain is on
questions Recallic already answers, where the AI does better with 20 memories than 10.

Trust trigger, simulated from the recorded trust scores (a low-trust retry assumed to give variant A's answer;
estimate only):

| trust_below | Right | Don't know | Wrong | Trick answered | Questions retried |
|---|---|---|---|---|---|
| off | 78 | 33 | 12 | 0 | 10 / 158 |
| 0.3 | 80 | 31 | 12 | 0 | 69 |
| 0.5 | 81 | 29 | 13 | 0 | 104 |
| 0.7 | 86 | 26 | 11 | 0 | 124 |
| 0.9 | 87 | 25 | 11 | 1 | 157 |

Trust scores are low on this conversation (the trust model's calibration does not transfer between datasets;
features/trust.py), so the trigger only matches A's gain by retrying most questions.

**Decision:** not the pick for the benchmark (variant A is simpler and as good). `recall.adaptive` stays built and
off; it is for deployments that want deeper recall only where it is needed, with `trust_below` calibrated on their
own data.

## Why Recallic declines answerable questions (conv-47) and what reading deeper costs

Re-running recall on the 23 answerable conv-47 questions the benchmark recorded as declined
(scratch diagnosis, no LLM): the evidence was in the 10 memories the reader saw for only 6. For 16 it was ranked
14th to 232nd, so "none of these answers" was right; the rest were rule rejections that look justified (the
evidence was another speaker's, or needed the previous message: "Their name is Luna."). The lever is ranking.

Retry on decline reading more memories (`recall.adaptive`, deep off), LoCoMo dev retrieval, answer check only:

| | Answerable wrongly declined (of 762) | Trick questions declined (of 237) | Recall time for 999 questions |
|---|---|---|---|
| current | 60 | 77 | 96 s |
| retry reading 20 | 38 | 51 | 133 s |
| retry reading 40 | 26 | 36 | 171 s |

About one trick question answered per answerable question rescued: the trade already rejected for lowering the
threshold, so it stays off for Recallic's own answers. With an AI writing the answer the trick questions mostly
stop at the AI (conv-44: 0 of 35 answered with the 20-memory decline retry), so it may suit "Recallic + the AI"
deployments; that needs its own held-out run before any claim.

Re-ranking before reading (`recall.adaptive.rerank_first`: the retry re-ranks the top 50 with the cross-encoder,
then the answer check reads the top 10 as usual), LoCoMo dev:

| | Answerable wrongly declined (of 762) | Trick declined (of 237) | recall@10 | Recall time, 999 questions |
|---|---|---|---|---|
| current | 60 | 77 | 0.701 | 96 s |
| retry: re-rank, read 10 | 30 | 53 | 0.729 | 152 s |
| retry: re-rank, read 20 | 22 | 43 | 0.733 | 180 s |

A better ratio than reading deeper, still close to one-for-one. Of the 134 first-pass declines, the re-rank retry
answered 54: 30 answerable, but only 12 of those with an evidence memory on top (the rest may be wrong answers), and
24 trick questions. A stricter bar for retry answers does not separate them: at +1.5 above the threshold, 27
answerable (10 with evidence on top) against 14 trick questions. Decline retries are a dead end in every form tried;
off. The next step is a better first-pass ranking (the evidence is in the top 50 but not the top 10).

In cautious mode (our reader + verifier), the same re-rank retry, LoCoMo dev:

| cautious | Answerable wrongly declined (of 762) | Trick declined (of 237) | recall@10 |
|---|---|---|---|
| current | 169 | 145 | 0.634 |
| retry: re-rank, read 10 | 116 | 119 | 0.687 |

About two answerable questions rescued per trick question answered: the best ratio found, but it still adds
answers to trick questions (and not every rescue is a right answer), so it stays off. An option for the owner to
weigh for cautious mode; it would need a held-out run (LoCoMo test, once) before any decision.

### Cautious-mode re-rank retry on LoCoMo test (held out, run once)

**Rule, written before the run:** turn it on for cautious mode only if, on LoCoMo test, it rescues at least twice
as many answerable questions as it adds answered trick questions (the dev ratio), and recall@10 does not fall.
Otherwise it stays off. Run: `RECALLIC_CONFIG=<cautious, ± adaptive rerank_first limit 10> eval/benchmarks/locomo.py
--split test` (`../../index_key/locomo_test_caut*.json`).

Result (1 Dec 2026, run once; `../../index_key/locomo_test_caut.json`, `locomo_test_caut_rf10.json`):

| cautious, LoCoMo test | Answerable wrongly declined (of 778) | Trick declined (of 209) | recall@10 | multi-hop | Recall time |
|---|---|---|---|---|---|
| current | 170 (21.9%) | 142 (67.9%) | 0.603 | 0.325 | 251 s |
| retry: re-rank, read 10 | 103 (13.2%) | 112 (53.6%) | 0.664 | 0.348 | 440 s |

67 answerable questions rescued against 30 more trick questions answered (2.2 to 1; dev 2.0 to 1) and recall@10
up: **the rule above is met.** Still a trade (cautious mode declines fewer trick questions: 68% -> 54%, still well
above balanced mode's 32%) and not every rescue is a right answer (this measures retrieval, not answers), so it
goes to the owner as an option for cautious mode, not on for balanced or helpful.
