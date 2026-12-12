# recall.split round two on blind fresh set 7 (PROTOCOL.md amendment 8), 12 Dec 2026

Set: eval/data/fresh/memoryagentbench/set7.json (6,000 facts; 60 single-hop, 120 multi-hop: 80 two-hop, 40
three-hop), written by a separate agent that did not read Recallic's code, the splitter, its training data, sets 1-6
or results; 89 relations, 26 entity types, wording of its own. Code frozen at commit 9e134c95 (backend and
config.yaml unchanged at run time), splitter v5, default `recall.split` settings. Run once per arm (`run.sh`): one
fact per message, top 10, run_recallic.py fact arm, bge-small. Recallic's own answer, no LLM; correct = gold
contained in it (normalised; `score.py`).

| Own answer | split off: correct / wrong / declined | split on: correct / wrong / declined |
|---|---|---|
| Single-hop (60) | 52 / 6 / 2 | 52 / 6 / 2 |
| Two-hop (80) | 5 / 67 / 8 | 63 / 12 / 5 |
| Three-hop (40) | 1 / 34 / 5 | 30 / 6 / 4 |
| Multi-hop total (120) | 6 / 101 / 13 | 93 / 18 / 9 |

Recall median: single-hop 136 -> 143 ms, multi-hop 146 -> 323 ms.
Per question, off -> on: no single-hop answer changed. Multi-hop wrong -> correct 78, declined -> correct 11,
wrong -> declined 6, correct -> declined 2, declined -> wrong 1.

## Decision (pre-registered rule)

No single-hop answer got worse and multi-hop wrong answers fell (101 -> 18), so by the rule in amendment 8
`recall.split` may be offered as an opt-in. It stays off by default. It is not shipped yet: the model still needs
packaging (weights are not in the repo; the feature needs torch).

## How much this result is worth (looked at after the run)

- The caveat registered in advance applies. Set 7's writer was the same kind of model as set 6's, and set 6's
  wordings are in v5's training data. 37 of set 7's 120 multi-hop questions use the two-sentence form ("Consider
  ... . Which ... that person ...?") that set 6 introduced; 226 of set 7's 1,217 four-word patterns (names masked)
  also occur in set 6. The relations and most wording are new, but this is an easier test than set 6 was.
- So the honest reading: 93 of 120 on questions worded like the ones it was trained for; expect less on wording from
  a different kind of writer (set 6, before its wordings were used: 46 of 120).
- The splitter marked a phrase in 1 of the 60 single-hop questions; that answer did not change.
- Safety checks with v5 on (eval/results/splitter_round2_2026-12-12): updates set identical (33 / 5 / 1 of 39),
  LoCoMo dev identical in every number apart from timings.
