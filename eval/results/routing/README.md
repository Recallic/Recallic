# Routing: deeper search only for some questions (3 Dec 2026)

Feature 4 of the 3 Dec list: escalate to deep recall (`recall.rerank`) on question markers instead of on a decline.
Two variants on the existing switch `recall.rerank.auto` (deep recall for "spread-out" questions: "what kinds of",
"both", "X and Y", "in common"; off by default):

- `auto`: the existing rule (`.phase6_data/cfg_auto.yaml`)
- `auto_time`: plus time words ("when", "before", "after", "first", "how long", ...; new switch
  `recall.rerank.auto_time`, prototype, `.phase6_data/cfg_auto_time.yaml`)

| | recall@10 | multi-hop / multi-session | temporal | declines | recall time |
|---|---|---|---|---|---|
| LoCoMo dev, default (`ranking/locomo_dev_c100.json`) | 0.673 | 0.379 | 0.816 | 33/762, trick 69/237 | 511 s |
| LoCoMo dev, auto | 0.673 | 0.379 | 0.816 | same | 635 s |
| LoCoMo dev, auto_time | 0.673 | 0.379 | 0.816 | same | 737 s |
| LongMemEval 100 mixed, default (`lme_s5_reuse_base.json`) | 0.785 | 0.573 | 0.720 | 9/94, unanswerable 2/6 | 35 s |
| LongMemEval 100, auto | 0.798 | 0.593 | 0.747 | same | 49 s |
| LongMemEval 100, auto_time | 0.793 | 0.653 | 0.667 | same | 80 s |
| **LongMemEval 500, default** (`lme500_base.json`) | 0.777 | 0.626 | 0.702 | 46/470, 13/30 | 141 s |
| **LongMemEval 500, auto** (`lme500_auto.json`) | **0.785** | 0.642 | 0.714 | same | 230 s |

LoCoMo: no effect, because re-ranking already runs on every LoCoMo recall (`recall.rerank.first: chat` since 2 Dec).
LongMemEval (user/assistant chats, where `first: chat` does not re-rank): the existing `auto` rule gives a small,
consistent gain (500 questions: +0.008 recall@10; knowledge-update 0.935 -> 0.942, multi-session 0.626 -> 0.642,
temporal 0.702 -> 0.714; no category worse; declines identical) for 1.6x recall time. The time-word variant
hurts temporal questions and costs 2.3x: rejected, code removed 3 Dec 2026.

Owner's decision (3 Dec 2026): `recall.rerank.auto` stays off for now (small gain, slower recall).
