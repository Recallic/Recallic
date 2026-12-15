# recall.split (splitter v5) on blind fresh set 8, a different kind of writer (PROTOCOL.md amendment 9), 15 Dec 2026

Set: eval/data/fresh/memoryagentbench/set8.json (6,000 facts; 60 single-hop, 120 multi-hop: 80 two-hop, 40
three-hop). Built by generate8.py: set 7's machinery and tables with a new seed, and every question template, nesting
noun phrase and lead-in sentence written by gpt-4.1 (write_templates8.py, gpt_templates8.json) from each relation's
types and fact sentence only. Not read by us before the run. Code frozen at commit cd96cfec (backend and config.yaml
unchanged during the run), splitter v5 (ONNX, the weights of `splitter.RELEASE`), default `recall.split` settings.
One fact per message, top 10, run_recallic.py fact arm, bge-small; Recallic's own answer, no LLM; correct = gold
contained in it (normalised; score.py). Each arm once (run.sh), 12:28-12:40 IST.

| Own answer: correct / wrong / declined | Single-hop (60) | Two-hop (80) | Three-hop (40) | Multi-hop (120) |
|---|---|---|---|---|
| A: current default (nested guard on, split off) | 42 / 4 / 14 | 1 / 14 / 65 | 0 / 0 / 40 | 1 / 14 / 105 |
| B: guard off, split off (amendment 8's "off") | 50 / 4 / 6 | 3 / 66 / 11 | 0 / 25 / 15 | 3 / 91 / 26 |
| C: split on (v5) | 47 / 6 / 7 | 60 / 10 / 10 | 25 / 5 / 10 | 85 / 15 / 20 |

Recall median: single-hop 268 -> 276 ms, multi-hop 280 -> 513 ms (B -> C).

## Decision (pre-registered rules)

1. **Opt-in stands (C vs B): FAILED.** Multi-hop wrong fell (91 -> 15), but single-hop got worse: correct 50 -> 47,
   wrong 4 -> 6. Per question B -> C, single-hop: 1 correct -> wrong, 1 declined -> wrong, 2 correct -> declined.
   By the rule, the opt-in is to be withdrawn from the docs (pending the owner's decision; see below).
2. **Default-on (C vs A): FAILED**, as expected: single-hop wrong 4 -> 6, multi-hop wrong 14 -> 15.

## What failed (looked at after scoring)

All four single-hop changes are possessive wordings the GPT writer used for one-step questions, which the splitter
reads as a nested phrase: "What is the country of the Orinoco's source?" (wrong), "What company owns Izvestia's
newspaper?" (wrong), "What is the main river running through Rotterdam's city center?" (declined), "Who is Eleanor
Roosevelt's husband or wife?" (declined). Possessives are common in real questions, so this is a real weakness.

Multi-hop held up on the new wording: 85 of 120 correct (set 7: 93 of 120), wrong 91 -> 15 against B.

The nested guard (arm A) withheld 8 correct single-hop answers here (B 50 -> A 42): 8 of the 60 GPT-worded one-step
questions are flagged as nested; the 15 Dec detector change (eval/results/nested_openings_2026-12-15, applied after
this run) does not change those 8.

Set 8 is development data from here on.
