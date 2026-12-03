# Sentence keys for long messages (prototype, 3 Dec 2026): not useful as built

Config `memory.split` (off by default; `.phase6_data/cfg_split.yaml`): a message of 3+ sentences gets one extra
embedding per sentence (deterministic splitter, `backend/brain/features/split.py`, abbreviations and list markers
handled), stored in `memory_parts` and indexed under the same memory; a memory scores as its best key. The stored
text, what the reader reads, quotes and deletion are unchanged; deletion removes every key (tests/test_split.py, also
against the C++ engine).

Message lengths: LoCoMo turns median 20 words (44% have 3+ sentences); LongMemEval user turns median 32, assistant
turns median 268 words (86% have 6+ sentences).

| | recall@10 | multi-hop / multi-session | wrongly declined | trick / unanswerable declined |
|---|---|---|---|---|
| LoCoMo dev, default (`ranking/locomo_dev_c100.json`) | 0.673 | 0.379 | 33/762 | 69/237 |
| LoCoMo dev, split (`locomo_dev_split.json`) | 0.669 | 0.365 | 36/762 | 69/237 |
| LongMemEval 100 mixed (`--stride 5`, fresh store), default (`lme_s5_base.json`) | 0.785 | 0.573 | 9/94 | 2/6 |
| LongMemEval 100 mixed, split (`lme_s5_split.json`) | 0.788 | 0.589 | 9/94 | 2/6 |

Single-session-assistant questions (the long replies) unchanged at 0.909. Short chat turns cut into fragments
match too eagerly (LoCoMo slightly worse); on LongMemEval the gain is within noise. Rejected; the code was removed on 3 Dec 2026 (owner's decision), these results stay.
