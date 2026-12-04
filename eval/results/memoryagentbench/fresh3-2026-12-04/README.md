# Value guard for `recall.supersede`, clean test on fresh set 3 (2026-12-04)

Protocol: [PROTOCOL.md amendment 4](../../../memoryagentbench/PROTOCOL.md), written before set 3 existed. Set:
`eval/data/fresh/memoryagentbench/set3.json`, written by a third separate agent that saw neither Recallic's code nor
sets 1 and 2 (6,107 facts, 87 relations including deliberately close phrasings such as "plays for" / "plays its home
games at", 160 changed pairs, 30 changed twice; 100 single-hop, 50 multi-hop). One fact per message, gpt-4o-mini,
the benchmark's prompt and substring scoring, top 10. Each run once.

## Results

| Accuracy % | Single-hop (100) | Multi-hop (50) |
|---|---|---|
| **Loose + value guard (default)** | **83** | **16** |
| Loose, no value guard (amendment 3) | 65 | 12 |
| Rule off | 27 | 6 |

| Single-hop diagnostics | Guard | No guard | Off |
|---|---|---|---|
| AI answer contains an outdated value | 14 | 19 | 70 |
| Right value in the top 10 | 95 | 78 | 95 |
| Recallic's own answer right (no LLM) | 86 | 70 | 53 |

Without the guard, the right value left the top 10 in 17 questions (95 -> 78): different relations of one subject were
merged, which set 3's close phrasings provoke. With the guard the top 10 keeps the right value as often as with the rule
off (95).

## Development (before the test; guard-dev-2026-12-04/)

Set 2 with the guard: single-hop 76 (74 without), multi-hop 10 (12 without; one question). Offline on saved top-10
lists, wrongful drops: MemoryAgentBench dev 6 -> 4, set 1 2 -> 0, set 2 5 -> 0. Safety: 0 firings over 1,789,894
message pairs of LoCoMo and the as_of and updates dev sets.

Cost: $0.027 (ledger.json in each folder).
