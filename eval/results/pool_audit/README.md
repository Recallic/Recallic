# Where recall loses the evidence (2026-11-29, LoCoMo dev)

Research roadmap step 4. `eval/pool_audit.py .phase6_data/locomo/locomo10.json locomo_dev.json` (bge-small, balanced,
recall.candidate_pool 200, search followed to depth 1000). 760 answerable dev questions with marked evidence;
conversations have about 630 memories. "Found" = any evidence memory (a question can have several).

| | n | in the candidate pool | only deeper (201-1000) | vector search @1 / @10 | ranker @1 / @10 | served (of 10) |
|---|---|---|---|---|---|---|
| all | 760 | 98.6% | 1.5% | 30.7% / 66.1% | **36.3% / 74.1%** | 75.8% |
| 1 multi-hop | 142 | 99.3% | 0.7% | **21.1% / 66.9%** | 18.3% / 64.1% | 62.7% |
| 2 temporal | 156 | 98.7% | 1.3% | 47.4% / 75.0% | 51.9% / 84.0% | 82.7% |
| 3 open-domain | 44 | 90.9% | 9.1% | 11.4% / 43.2% | 15.9% / 52.3% | 38.6% |
| 4 single-hop | 418 | 99.0% | 1.0% | 29.7% / 64.8% | 38.8% / 76.1% | 81.6% |

Findings:

1. **The candidate pool is not the bottleneck.** The evidence reaches the ranker for 98.6% of questions; a deeper
   pool would add 1.5% (mostly open-domain). Every miss is found within depth 1000. (The pool is a large share of
   a 630-memory conversation, so this says little about search quality on its own.)
2. **Ranking is where it is lost:** 98.6% in the pool, 74.1% in the top 10, 36.3% first.
3. **On multi-hop questions the ranker is worse than plain vector search** (top 1: 18.3% vs 21.1%; top 10: 64.1%
   vs 66.9%). 97% of these questions have more than one evidence message. On every other category the ranker
   improves on vector search (single-hop top 1: 38.8% vs 29.7%).
4. Open-domain questions lose most after ranking: 52.3% ranked in the top 10 but 38.6% served, so recall declines
   many of them.

Next: find which ranker features push multi-hop evidence down (and whether a fused rank with the vector order
helps there), tuned on dev only.
