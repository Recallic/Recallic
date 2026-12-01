# Expanded index keys (memory.index_key; 1 Dec 2026)

Idea (LongMemEval paper, arXiv 2410.10813, "key expansion", there with LLM-written facts): embed each memory under
more than its own words. Here, only what store already derives, no LLM (`backend/brain/memory/index_key.py`):
- `speaker`: first-person statements rewritten with the recorded speaker ("I adopted a puppy" -> "Melanie adopted a
  puppy"); not for the asker's own messages (speaker user/human/me)
- `dates`: relative dates resolved inline ("yesterday [7 May 2023]")
- `facts`: the rule-extracted facts appended

Only the embedding changes; stored text, full-text search and results are unchanged. bge-small, balanced mode.

## LoCoMo dev (999 questions; development data)

| Key | recall@10 | single-hop | multi-hop | temporal | open-domain | Answerable wrongly declined | Trick declined (of 237) |
|---|---|---|---|---|---|---|---|
| message (current) | 0.701 | 0.812 | 0.375 | 0.817 | 0.280 | 7.9% | 32.5% |
| + speaker | 0.718 | 0.821 | 0.403 | 0.832 | 0.349 | 6.4% | **28.3%** |
| + dates | 0.707 | 0.817 | 0.381 | 0.830 | 0.273 | 7.3% | 32.5% |
| + facts | 0.703 | 0.815 | 0.372 | 0.817 | 0.303 | 7.7% | 32.5% |
| all three | 0.718 | | | | | 6.2% | 28.7% |

`speaker` finds more (multi-hop and open-domain most) but answers 10 more trick questions while declining 11 fewer
answerable ones: the same one-for-one trade as lowering the decline threshold, rejected before (a wrong answer is
worse than a refusal). `facts` adds little: on chat-style text the rule facts are sparse.

Other development sets, `dates` and `speaker`: our retrieval set (`run_eval --split dev`) unchanged (hit@1 0.93,
answer 0.93, false abstain 3.6%); Gemini update batches 1-8 (240) identical (145 correct, 26 wrong).

## LoCoMo test (held out), the one candidate (`dates`), run once

| Key | recall@10 | temporal | Answerable wrongly declined | Trick declined |
|---|---|---|---|---|
| message (current) | 0.6587 | 0.650 | 9.0% | 31.6% |
| + dates | 0.6585 | 0.655 | 9.1% | 32.1% |

No gain on held-out data.

## `speaker` with the ranker refitted on speaker-resolved keys

The trick-question cost came from scores fitted on plain keys. Refit with the shipped procedure
(`RECALLIC_CONFIG=<speaker on> eval/ranker_variant.py locomo10.json OUT --refit by_size`: our dev retrieval
scenarios + LoCoMo dev, cross-validated, threshold at 5% wrong declines out of fold). The refitted ranker is
`ranker_speaker_refit.json` (CV hit@5 0.821; threshold 0.0385). Loaded with `RECALLIC_RANKER_MODEL`.

| | recall@10 | multi-hop | Answerable wrongly declined | Trick declined |
|---|---|---|---|---|
| LoCoMo dev, current | 0.701 | 0.375 | 7.9% | 32.5% |
| LoCoMo dev, speaker | 0.718 | 0.403 | 6.4% | 28.3% |
| LoCoMo dev, speaker + refit (fitting data) | 0.707 | | 7.6% | 32.9% |
| **LoCoMo test, current** | 0.659 | 0.363 | 9.0% | 31.6% |
| **LoCoMo test, speaker + refit (held out, run once)** | **0.669** | **0.390** | **8.9%** | **33.0%** |

Unchanged with speaker + refit: our dev retrieval set (hit@1 0.93, false abstain 3.6%), the fresh retrieval set
(hit@1 0.84, answer 0.80, false abstain 12%, abstain accuracy 0.93) and Gemini update batches 1-8 (145 correct,
26 wrong of 240).

LongMemEval_S, first 100 questions (fresh storage for each; about 19 and 24 minutes on the Mac CPU):

| | recall@10 | multi-session | single-session | Answerable wrongly declined | Unanswerable declined |
|---|---|---|---|---|---|
| current | 0.804 | 0.420 | 0.984 | 9 of 94 | 4 of 6 |
| speaker + refit | 0.801 | 0.409 | 0.984 | 10 of 94 | 4 of 6 |

## Decision
All stay off. `speaker` + the refitted ranker gains on LoCoMo test (+0.010 recall@10, +0.027 multi-hop, no
trick-question cost) but is slightly worse on LongMemEval (-0.004, one more wrong refusal of 94): too small and
mixed to change the shipped ranker for. Not worth more work now; the larger lever on held-out data is answerable
questions declined (conv-47: 19 of the 38 questions still unanswered with 20 memories were declines).
