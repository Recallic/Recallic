# MemoryAgentBench FactConsolidation, 262k (2026-12-04)

Protocol: [eval/memoryagentbench/PROTOCOL.md](../../../memoryagentbench/PROTOCOL.md), written before the run. Recallic
untuned (repo commit e427c1a6, default config.yaml), each arm run once. Answer model gpt-4o-mini, temperature 0.7,
max 10 tokens, the benchmark's own prompt and substring-exact-match scoring; top 10 memories.

## Results (accuracy %, 100 questions per set)

| | Single-hop (sh_262k) | Multi-hop (mh_262k) |
|---|---|---|
| Recallic, 4096-token chunks (the paper's setting for Mem0, Cognee, Zep, MIRIX) | **50** | 4 |
| Recallic, 512-token chunks (the paper's setting for the RAG agents on this task) | **59** | 4 |
| Recallic, one fact per message (not a benchmark setting) | **51** | 5 |
| *Published, paper Table 3 (gpt-4o-mini; run by the paper's authors):* | | |
| HippoRAG-v2 | 54 | 5 |
| BM25 | 48 | 3 |
| gpt-4o-mini reading the whole context | 45 | 5 |
| MemGPT / Cognee | 28 / 28 | 3 / 3 |
| Mem0 | 18 | 2 |
| Zep | 7 | 3 |

Source of the published rows: Hu et al., arXiv 2507.05257 v4 (ICLR 2026), Table 3, read verbatim from the PDF
(published_rows.json). **Correction (same day):** the paper (section 4.1) uses 512-token chunks for the RAG agents on
this task (BM25, HippoRAG-v2, the embedding RAGs) and 4096 for Mem0, Cognee, Zep and MIRIX; the repo's dataset config
says 4096, which PROTOCOL.md followed in calling 4096 "the main-table input". Both Recallic arms were registered
before the run, so the like-for-like comparisons are: 512 (59) against BM25 (48) and HippoRAG-v2 (54); 4096 (50)
against Mem0 (18), Cognee (28) and Zep (7).

## Diagnostics (recorded, not the score)

- **Correct value in the top 10 memories (single-hop):** 4096 chunks 96 / 100, 512 chunks 94 / 100, one fact per
  message 100 / 100.
- **Why the one-fact arm still scored 51:** of its 49 single-hop misses, 45 had both the old and the new value in the
  top 10 and gpt-4o-mini answered with the older one, usually the real-world value (e.g. "AppleWorks was developed by
  Apple Inc." over the newer "… by Boeing"). 4 misses answered with a value whose serial number is larger than the
  gold's (the newest fact may not have been retrieved).
- **Recallic's own extractive answer, no LLM** (right / answered of 100), single-hop: 4096 chunks 59 / 99, 512
  chunks 60 / 98, one fact 67 / 99; multi-hop: 3 / 73, 2 / 63, 3 / 82.
- **Timings (Apple M-series, embedded engine):** storing 67 chunks 7 s, 537 chunks 39 s, 18,332 facts 383 s
  (~21 ms each); recall median 2.6 s (4096 chunks), 0.59 s (512), 0.14 s (one fact).
- **Cost:** $1.77 of gpt-4o-mini (ledger.json), including about 20 calls repeated after a rate-limit stop.

## Files

`answers_<arm>.json` every answer and score; `recallic_<arm>.json` per question the status, Recallic's own answer,
timing and the top-10 memories (first 200 characters each; the full text is the public dataset, rebuilt with
`eval/memoryagentbench/prepare.py`); `report.json`; `ledger.json`.
