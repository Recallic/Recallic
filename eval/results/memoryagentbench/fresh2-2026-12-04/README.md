# Looser `recall.supersede` guards, clean test on fresh set 2 (2026-12-04)

Protocol: [PROTOCOL.md amendment 3](../../../memoryagentbench/PROTOCOL.md), written before set 2 existed. Set:
`eval/data/fresh/memoryagentbench/set2.json`, written by a second separate agent that saw neither Recallic's code nor
set 1 (6,000 facts, 51 relation types, 160 changed pairs, 30 changed twice; 100 single-hop, 50 multi-hop). One fact per
message, gpt-4o-mini, the benchmark's prompt and substring scoring, top 10. Each run once.

## Results

| Accuracy % | Single-hop (100) | Multi-hop (50) |
|---|---|---|
| **Loose rule (default)** | **74** | **12** |
| Strict rule (4 Dec morning) | 64 | 6 |
| Rule off | 32 | 6 |

| Single-hop diagnostics | Loose | Strict | Off |
|---|---|---|---|
| AI answer contains an outdated value | 21 | 35 | 67 |
| Right value in the top 10 | 90 | 94 | 96 |
| Recallic's own answer right (no LLM) | 75 | 67 | 51 |

## Development (before the test; loose-dev-2026-12-04/)

Fresh set 1: single-hop 25 (off) / 65 (strict) -> 85 (loose); multi-hop 14 / 24 -> 26.
MemoryAgentBench 6k / 32k / 64k single-hop: strict 93 / 86 / 95 -> loose 98 / 88 / 97; multi-hop 33 / 16 / 14 -> 37 / 16 / 14.
Safety: 0 firings over 1,789,894 message pairs of LoCoMo and the as_of and updates dev sets (after adding the question,
"you" and named-subject guards; before them it fired 18 times, all chitchat or questions).

## False merges found in the test (diagnosis after the run)

The right value left the top 10 in 7 single-hop questions because the loose rule treated two different statements
about the same subject as one, when the differing part held the relation as well as the value:
"Top Gun was produced in India" -> "Top Gun was shot in English"; "Being and Nothingness was published in 1940" ->
"… was composed in the French language"; "Borussia Dortmund is an American football team" -> "… is based in Dortmund";
"Sachin Tendulkar is a recipient of the Order of Australia" -> "… is a native speaker of Hindi"; "FC Porto plays its
league matches in …" -> "… plays its home games in Porto"; "The band The Cranberries originated in …" -> "The band
The Sugarcubes originated in …"; and "Jawaharlal Nehru serves as head of state of Australia" -> "… of Portugal" (the
statement's real subject is the country at the end). Net effect is still positive (74 vs 64), but these are the
next guard to fix, on dev data, with a new fresh set to test.

Cost: $0.028 (ledger.json in each folder); dev $0.047.
