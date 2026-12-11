# recall.chain on held-out fresh set 5 (PROTOCOL.md amendment 6), 11 Dec 2026

Set: eval/data/fresh/memoryagentbench/set5.json (6,000 facts; 60 single-hop, 120 multi-hop: 80 two-hop, 40
three-hop), written by a separate agent that did not read Recallic's code, sets 1-4 or results. Run once per arm:
one fact per message, top 10, run_recallic.py fact arm, bge-small. Both arms have mark_loose + fold_duplicates on;
only recall.chain differs. Recallic's own answer, no LLM; correct = gold contained in it (normalised).

| Own answer | chain off: correct / wrong / declined | chain on: correct / wrong / declined |
|---|---|---|
| Single-hop (60) | 45 / 9 / 6 | 44 / 9 / 7 |
| Two-hop (80) | 4 / 52 / 24 | 16 / 33 / 31 |
| Three-hop (40) | 0 / 34 / 6 | 2 / 19 / 19 |
| Multi-hop total (120) | 4 / 86 / 30 | 18 / 52 / 50 |

Recall median: single-hop 143 -> 140 ms, multi-hop 157 -> 277 ms.
Per question, off -> on: multi-hop wrong -> correct 14, declined -> correct 1, wrong -> declined 28,
correct -> declined 1, **declined -> wrong 8**; single-hop correct -> declined 1 ("Which country does the city of Doha
belong to?" read as two steps).
Depth rule on set 5 wording: single-hop 57/60 read as one step; two-hop 49/80 as two (16 as one, 15 as three);
three-hop 31/40 as three.

Pre-registered rule: chain stays on only if multi-hop wrong falls (it did, 86 -> 52) and single-hop does not drop
(it dropped, 45 -> 44 correct). So recall.chain went back to OFF in config.yaml (11 Dec 21:10 IST). The gain is far
smaller than on dev (multi-hop correct 20 -> 107 of 250 there; 4 -> 18 of 120 here): the dev numbers were tuned on
those sets and overstate it.
