# recall.supersede.mark_loose + recall.fold_duplicates, off vs on (dev only, 2026-12-11)

Both settings switched together (on = both true; off = config.yaml as shipped). Embedder st:BAAI/bge-small-en-v1.5,
no LLM. Driver: `run_all.sh`; own-answer scoring: `score_mab.py` (MemoryAgentBench's substring match).
All data here is development data: the updates dev set, LoCoMo dev, and MemoryAgentBench fresh sets 1-4 (already
diagnosed while building recall.supersede, so not held out).

## MemoryAgentBench fresh sets 1-4, Recallic's own answer (`mab_own_answer_summary.json`)

| | correct | wrong | declined |
|---|---|---|---|
| single-hop (350), off | 243 | 89 | 18 |
| single-hop (350), on | 271 | 57 | 22 |
| multi-hop (250), off | 20 | 175 | 55 |
| multi-hop (250), on | 20 | 172 | 58 |

Per question, off -> on: single-hop 29 wrong -> correct, 3 wrong -> declined, 1 correct -> declined
(fresh4_sh|35, "Latin"); multi-hop 3 wrong -> declined. No question went to wrong. Gold answer in top 10 unchanged.

## Updates dev set (`updates_off.json`, `updates_on.json`)

Identical: 33 correct, 5 declined, 1 other, 0 wrong of 39.

## LoCoMo dev retrieval (`locomo_dev_off.json`, `locomo_dev_on.json`)

Identical in every reported number (timings aside).

Not measured separately: which of the two settings made the MemoryAgentBench change. The answer rule that comes with
mark_loose (a marked memory never gives the answer while the newer one is served) is the likely cause; word-for-word
repeats are rare in these sets.
