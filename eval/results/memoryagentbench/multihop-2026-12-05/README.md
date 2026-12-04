# LLM-free multi-hop (`recall.multi_hop`), clean test on fresh set 4 (2026-12-05)

Protocol: [PROTOCOL.md amendment 5](../../../memoryagentbench/PROTOCOL.md) and its two notes, written before the set 4
run. Code: `backend/brain/memory/recall_engine.py` (`_multi_hop`). Dev results: `../multihop-dev-2026-12-04/`.

**What it does:** after the first search, the names the top 3 results add to the question ("The author of X is
**Y**") become a second search (name + question); hits whose subject is that name ("Y was born in Z", "The capital of
Y is ...") take the last 4 of the top 10. Up to 2 rounds, for three-step chains. No LLM call.

## Fresh set 4 (written by a separate agent; 5,972 facts; 100 multi-hop: 70 two-step, 30 three-step; 50 single-hop)

Answers by Gemini (gemini-3.5-flash-lite, temperature 0; the owner asked not to use OpenAI on 5 Dec), the benchmark's
prompt and substring scoring, one fact per message, top 10. Run once.

| | Hop off | Hop on |
|---|---|---|
| Multi-hop answered right (of 100) | 1 | **30** |
| Single-hop answered right (%, of 50) | 74 | **74** |
| Right answer in the top 10, multi-hop (no LLM) | 1 | 36 |
| Right answer in the top 10, single-hop (no LLM) | 50 / 50 | 49 / 50 |
| Recall median | 98 ms | 335 ms |

## Safety: LoCoMo dev (5 conversations, 999 questions, retrieval only, no LLM)

| recall@10 | Hop off | Hop always on (rejected) | Hop, subject-first (shipped) |
|---|---|---|---|
| multi-hop | 0.476 | 0.455 | 0.476 |
| temporal | 0.896 | 0.845 | 0.896 |
| open-domain | 0.352 | 0.333 | 0.352 |
| single-hop | 0.892 | 0.866 | 0.892 |
| trick questions declined | 29.1 % | 33.3 % | 29.1 % |
| real questions wrongly declined | 4.3 % | 3.9 % | 4.3 % |

Recall time on chats (one LoCoMo conversation, 199 questions): 0.50 s -> 0.62 s per question (+24 %), the extra
searches run and their hits are filtered out. On by default since 5 Dec (config.yaml `recall.multi_hop`).

Files: `set4-on/`, `set4-off/` (every answer and score, the top 10 per question); `locomo-safety/` (the three LoCoMo
reports).
