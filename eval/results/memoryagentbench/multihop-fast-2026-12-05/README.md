# Faster multi-hop: keyword search for the name (`recall.multi_hop.fast`, 2026-12-05)

The hop used to run, per name, a full search (new embedding + vector search + keyword search over ~400 candidates)
and keep only the few lines whose subject is the name. The fast path runs a keyword search for the name, keeps the
lines about it, and scores only those against the question's own vector: no new embedding, no vector search.
In chats nothing passes the "about the name" filter, so it costs one keyword search per name.

No LLM in this comparison: the right answer in the top 10 (multi-hop / single-hop counts), and recall time.
Set 4 was the multi-hop clean test (multihop-2026-12-05) and is used here as a regression check only.

| Set | Hop off | Full search (shipped 5 Dec night) | Fast path | Recall median: full -> fast |
|---|---|---|---|---|
| MemoryAgentBench 6k / 32k / 64k, multi-hop (of 100) | 51 / 22 / 15 | 71 / 53 / 46 | 70 / 55 / 45 | 293 -> 93 ms |
| Fresh set 1, multi-hop (of 50) | 15 | 33 | 34 | 412 -> 115 ms |
| Fresh set 2, multi-hop (of 50) | 4 | 24 | 23 | 324 -> 121 ms |
| Fresh set 3, multi-hop (of 50) | 4 | 32 | 32 | 318 -> 120 ms |
| Fresh set 4, multi-hop (of 100) | 1 | 36 | 32 | 335 -> 130 ms |

Single-hop in the top 10 was identical between the full and fast paths on every set.
Multi-hop total: 295 (full) vs 291 (fast) of 550; all of the difference is on set 4.

LoCoMo dev, one conversation (199 questions, retrieval only): every recall@10 category and both decline rates identical
with the hop off and with the fast path; query time 89.5 s (off) -> 94.1 s (fast), +5 %, against +24 % for the full
search.

## Gemini-answered check of set 4 (2026-12-06)

Same setup as the published set 4 run (`../multihop-2026-12-05/set4-on`: gemini-3.5-flash-lite, temperature 0, the
benchmark's prompt and scoring, one fact per message, top 10), with the fast path (today's default). Set 4 had already
been run, so this is a regression check, not a held-out test. Files: `set4-fast/`.

| | Full search (published) | Fast path (shipped) |
|---|---|---|
| Multi-hop answered right (of 100) | 30 | 28 |
| Single-hop answered right (%, of 50) | 74 | 72 |
| Right answer in the top 10, multi-hop / single-hop (no LLM) | 36 / 49 | 32 / 49 |
| Recall median | 335 ms | 126 ms |

Every changed answer comes from a different top 10 (multi-hop: 4 lost, 2 gained; single-hop: 1 lost); where the top 10
was identical, Gemini gave the same verdict on all 150 questions. The fast path costs 2 multi-hop answers and 1
single-hop answer of 150 on set 4 for about 2.7x faster recall.
`fast: true` is the default (config.yaml).
