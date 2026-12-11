# Question splitter on fresh set 5 (11 Dec 2026)

Development result, not a public number. Set 5 is development data, and the splitter's training wordings were
extended after looking at its mistakes on sets 1 to 5. A public claim needs a set 6 written blind.

The splitter marks the innermost nested phrase of a question ("the league in which the Los Angeles Lakers
competes"), or nothing. Recall looks the phrase up ("What is <phrase>?"), puts Recallic's own answer in its place
and repeats until nothing is marked. No LLM anywhere; `recall.chain` off; default config.

## Results (own answer: correct / wrong / declined)

| Set 5 | Single recall | Perfect splits | Trained splitter |
|---|---|---|---|
| Multi-hop (120) | 4 / 86 / 30 | 58 / 34 / 28 | 57 / 34 / 29 |
| two-step (80) | 4 / 52 / 24 | 42 / 24 / 14 | 41 / 24 / 15 |
| three-step (40) | 0 / 34 / 6 | 16 / 10 / 14 | 16 / 10 / 14 |
| Single-hop (60) | 45 / 9 / 6 | not run | 45 / 9 / 6 |

- Trained splitter, multi-hop: 41 wrong -> correct, 13 declined -> correct, 15 wrong -> declined, 4 declined ->
  wrong, 1 correct -> declined, 0 correct -> wrong. 2.11 recalls per question.
- Single-hop: no phrase marked on any of the 60 questions, so every answer is unchanged.
- "Perfect splits" takes the phrases from the set 5 generator's own templates (`oracle_spans.py`).
- For comparison on the same set: `recall.chain` on 18 / 52 / 50 (`../chain_set5_2026-12-11`); Gemini splitting
  and answering 61 / 27 / 22 on 110 of the 120 (`../stepwise_set5_2026-12-11`).

## The model

bge-small-en-v1.5 encoder (33M parameters) with a start/end output per token; position 0 means no phrase.
Trained 3 epochs on 60,000 generated questions (`training/splitter/generate.py`, `train_splitter.py`), about
8 minutes on an M-series Mac. Phrase marking:

| File | With a phrase: exact / other / missed | No phrase: falsely marked |
|---|---|---|
| val_seen (2,000; new names) | 1036 / 3 / 0 of 1039 | 6 of 961 |
| val_unseen (2,000; relations never trained on) | 1428 / 35 / 1 of 1464 | 12 of 536 |
| dev_fresh (set 5 multi-hop + sets 1-5 single-hop) | 117 / 2 / 0 of 119 | 1 of 410 |

## Files

`oracle_run.py`, `oracle_spans.py`, `oracle_set5.json`, `oracle_summary.json`: perfect splits.
`model_run.py`, `model_set5.json`, `model_summary.json`: trained splitter end to end.
`build_dev.py`, `dev_fresh.jsonl`, `model_val.json`, `model_dev.json`: phrase-marking scores.
The scripts were run from a scratch folder; paths inside them point there. The model weights are not in the repo.
