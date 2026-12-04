# Clean test of `recall.supersede` on a fresh fact-consolidation set (2026-12-04)

Protocol: [PROTOCOL.md amendment 2](../../../memoryagentbench/PROTOCOL.md), written before the set existed. Set:
`eval/data/fresh/memoryagentbench/set1.json`, written by a separate agent that did not see Recallic's code, the rule or
our results (6,086 facts, 44 relation types, 160 updated subject+relation pairs, 30 of them updated twice; 100
single-hop and 50 multi-hop questions). One fact per message, gpt-4o-mini, the benchmark's prompt and substring
scoring, top 10. Each run once.

## Results

| Accuracy % | Single-hop (100) | Multi-hop (50) |
|---|---|---|
| Recallic, rule on (default) | **65** | **24** |
| Recallic, rule off | 25 | 14 |
| Recallic's own answer, no LLM, rule on (recorded) | 77 | 14 |
| Recallic's own answer, no LLM, rule off (recorded) | 53 | 8 |

The right value was in the top 10 for 98 (on) and 99 (off) of 100 single-hop questions. The AI's answer contained an
outdated value in 33 (on) vs 74 (off) single-hop questions.

## Where the rule did not fire (single-hop misses with the rule on, diagnosis after the run)

Of 35 misses, 33 showed both the outdated and the newest value; the rule did not fire because:
- **no form of "to be"** in the statement (25): "originates from", "studied at", "plays as", "plays its league
  matches in";
- **the changed value comes first** (examples among both groups; not counted separately): "William Shakespeare
  wrote Romeo and Juliet" -> later "Orhan Pamuk wrote Romeo and Juliet"; "John Warnock is the founder of Adobe" ->
  "Oliver Blume is the founder of Adobe". The rule only compares statements that share their start.

Both are deliberate guards (events like "I went to the gym with Raj"/"with Priya" must not replace each other).
Loosening them is a trade-off to be built on dev data and tested on another fresh set.

Cost: $0.018 (ledger.json in each folder).
