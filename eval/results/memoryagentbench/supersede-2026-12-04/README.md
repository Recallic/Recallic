# "Same statement, new value" on MemoryAgentBench FactConsolidation (2026-12-04)

Protocol: [PROTOCOL.md amendment 1](../../../memoryagentbench/PROTOCOL.md). Rule: `backend/brain/features/supersede.py`,
setting `recall.supersede` (off by default). One fact per message, gpt-4o-mini, the benchmark's own prompt and
scoring, top 10. Accuracy %, 100 questions per set.

## 262k (second run, after the first run's results were seen)

| | Single-hop | Multi-hop |
|---|---|---|
| Recallic, rule on | **82** | 8 |
| Recallic, first run (rule off) | 51 | 5 |
| Recallic's own answer, no LLM, rule on (recorded) | 90 | 4 |
| *Paper Table 3, gpt-4o-mini:* HippoRAG-v2 / BM25 / Mem0 / Zep | 54 / 48 / 18 / 7 | 5 / 3 / 2 / 3 |

Not a clean held-out test: the 262k set was run (rule off) and six of its misses were read before the rule was
written. The first run's main-table arm (4096-token chunks, 50 / 4) is unaffected: the rule compares whole memories,
and a chunk holds many facts.

Remaining single-hop misses with the rule on: 17 of 18 still showed an older value, where the rule did not fire
(phrasings without "is / was / are", e.g. "plays the position of", or values containing "and"). Not tuned further on
262k.

## Dev (6k / 32k / 64k; where the rule was built)

| Single-hop / multi-hop | 6k | 32k | 64k |
|---|---|---|---|
| Rule off | 52 / 18 | 64 / 13 | 60 / 11 |
| Rule on (simulated on the rule-off top 10) | 90 / 32 | 87 / 17 | 95 / 14 |
| Rule on (in recall) | 93 / 33 | 86 / 16 | 95 / 14 |

## Safety

Over every pair of messages in LoCoMo's 10 conversations and the as_of and updates dev sets (1,789,894 pairs) the
rule fired 0 times, so recall there is unchanged. Unit tests: tests/test_supersede.py (facts with several values,
events, other people's facts are left alone).

Cost: dev $0.11, 262k $0.013 (ledger.json in each folder).
