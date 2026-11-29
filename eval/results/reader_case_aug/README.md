# Case-augmented reader, version 1 (2026-11-29, development data)

`training/reader/train_case_aug.py --n 40000` on Kaggle (T4, 23.7 min): deepset/roberta-base-squad2 trained one more
pass on 40,000 SQuAD 2.0 training examples plus 39,975 lowercased copies (lr 1e-5). Compared with
`eval/reader_compare.py ... --reuse-current` (the current reader's numbers come from an earlier run of the same
script on the same code and data; the speaker fix in between does not touch these evals, which store no speaker).
Each reader's threshold is refitted on dev with the live policy (at most 5% of answerable dev questions with
evidence served are refused).

| | threshold | updates (90) correct / wrong / declined | Gemini hit@1 / answer match / false declines / traps declined | LoCoMo dev traps declined / real wrongly declined / answer F1 |
|---|---|---|---|---|
| current, live | -2.721 | 57 / 5 / 16 | 0.840 / 0.800 / 0.120 / 0.933 | 0.325 / 0.079 / 0.3758 |
| current, refitted | -2.323 | 56 / 5 / 19 | 0.827 / 0.787 / 0.133 / 0.967 | 0.333 / 0.083 / 0.3788 |
| version 1 | -2.867 | **70 / 3 / 12** | **0.853 / 0.813 / 0.107** / 0.833 | **0.367** / 0.096 / 0.3671 |

Dev fit: AUC 0.726 vs 0.732; unanswerable declined at the policy threshold 32.2% vs 33.9%.

Reading: much better on texting-style updates (+13 correct, 2 fewer wrong) and Gemini retrieval, but it answers
5 of the 30 Gemini trick questions instead of 1-2, and declines slightly more real LoCoMo questions. Answering a
trick question is a wrong answer, so version 1 is **not** made the default. Likely cause: SQuAD's unanswerable
questions are long Wikipedia paragraphs, while Recallic reads single short messages. Version 2
(`--sentences 30000`, training/reader/kaggle_case_aug_v2.ipynb) adds sentence-level answerable and same-topic
unanswerable examples. All numbers here are development data (every set has been looked at before); a reader that
wins must also be confirmed on an unseen batch (gemini_upd4).
