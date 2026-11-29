# Case-augmented reader, version 2 (2026-11-29, development data)

`training/reader/kaggle_case_aug_v2.ipynb` (Kaggle T4, 42 min): version 1's data (40,000 SQuAD 2.0 examples +
39,975 lowercased) plus 30,001 sentence-level examples (the sentence holding the answer, and another sentence of the
same paragraph as a same-topic unanswerable one) + 29,995 lowercased copies. Compared with `eval/reader_compare.py
... --reuse-current eval/results/reader_case_aug`; then a sweep of fixed thresholds (`sweep/`).

Dev fit (live policy, at most 5% of answerable dev questions refused): AUC 0.741 (current 0.732, version 1 0.726),
unanswerable declined 36.3% (current 33.9%), threshold -4.867.

| reader @ threshold | updates (90) c / w / d | Gemini hit@1 / answer match / false declines / traps declined | LoCoMo dev traps declined / real wrongly declined / F1 |
|---|---|---|---|
| current @ -2.721 (live) | 57 / 5 / 16 | 0.840 / 0.800 / 0.120 / 0.933 | 0.325 / 0.079 / 0.3758 |
| version 1 @ -2.867 (fitted) | 70 / 3 / 12 | 0.853 / 0.813 / 0.107 / 0.833 | 0.367 / 0.096 / 0.3671 |
| version 2 @ -4.867 (fitted) | 70 / 7 / 9 | 0.893 / 0.867 / 0.067 / 0.767 | 0.397 / 0.108 / 0.3769 |
| **version 2 @ -2.721** | **70 / 5 / 11** | **0.880 / 0.853 / 0.080** / 0.900 | **0.489** / 0.133 / **0.3798** |
| version 2 @ -3.5 | 71 / 5 / 10 | 0.893 / 0.867 / 0.067 / 0.867 | 0.468 / 0.123 / 0.3805 |
| version 2 @ -4.0 | 70 / 7 / 9 | 0.893 / 0.867 / 0.067 / 0.833 | 0.456 / 0.118 / 0.3798 |

Reading: the threshold fitted by the live policy (-4.867) is too permissive for texting-style data. At the live
threshold (-2.721), version 2 against the current reader: 13 more correct updates with the same 5 wrong; Gemini
better on every measure except trick questions (27 of 30 declined vs 28); LoCoMo declines 16 points more trick
questions (about 39 of 237) and has higher F1, at the cost of about 41 more real questions declined (of 760).
Fewer wrong answers overall, more refusals: in line with "a wrong answer is worse than a refusal".

Caveat: -2.721 was picked after looking at these sets (all development data). Before it ships: an unseen update
batch (gemini_upd4) and one run on LoCoMo test, version 2 @ -2.721 vs the current reader.
