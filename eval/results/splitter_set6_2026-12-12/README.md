# recall.split on blind fresh set 6 (PROTOCOL.md amendment 7), 12 Dec 2026

Set: eval/data/fresh/memoryagentbench/set6.json (6,000 facts; 60 single-hop, 120 multi-hop: 80 two-hop, 40
three-hop), written by a separate agent that did not read Recallic's code, the splitter, its training data, sets 1-5
or results; 112 relations, 24 entity types, wording of its own. Code frozen at commit 9ff86c74, splitter v3, default
`recall.split` settings. Run once per arm (`run.sh`): one fact per message, top 10, run_recallic.py fact arm,
bge-small. Recallic's own answer, no LLM; correct = gold contained in it (normalised; `score.py`).

| Own answer | split off: correct / wrong / declined | split on: correct / wrong / declined |
|---|---|---|
| Single-hop (60) | 51 / 4 / 5 | 47 / 6 / 7 |
| Two-hop (80) | 5 / 58 / 17 | 32 / 26 / 22 |
| Three-hop (40) | 0 / 30 / 10 | 14 / 16 / 10 |
| Multi-hop total (120) | 5 / 88 / 27 | 46 / 42 / 32 |

Recall median: single-hop 142 -> 151 ms, multi-hop 153 -> 273 ms.
Per question, off -> on: multi-hop wrong -> correct 35, declined -> correct 8, wrong -> declined 16,
correct -> declined 2, **declined -> wrong 5**; single-hop **correct -> wrong 2, correct -> declined 2**.

## Decision (pre-registered rule)

Multi-hop wrong answers fell (88 -> 42), but single-hop got worse (correct 51 -> 47, wrong 4 -> 6), so by the rule
in amendment 7 `recall.split` is **not offered as an opt-in yet and stays unreleased**; it stays off by default.

The gain is far smaller than on the development sets (multi-hop correct 4 -> 93 of 120 on set 5, 5 -> 46 of 120
here): the dev numbers were tuned on those sets' wording and overstate it.

## What went wrong (looked at after the run; set 6 is development data from here on)

- **One-step questions read as two steps: 6 of 60** (0 of 410 on the dev wordings). All four lost answers are of
  this kind: a noun phrase with "of" that is the thing asked about, not a nested lookup ("which team is the fiercest
  rival of X", "which city hosts the headquarters of X", "which genre is the music of X classified as").
- **Multi-hop: a phrase was marked in 117 of 120**, yet only 46 were answered correctly. Seen in the misses:
  two-sentence questions ("Start with ... . Who employs the most people in that city?", "Let's look at ... . What is
  ... of that airline?") where the model marks "that team" / "that airline" or only the inner phrase; relative
  clauses cut short ("the newspaper Marie Curie writes a column"); and steps the reader could not answer from the
  facts' wording.
