# Cautious mode with Recallic's reader (2026-11-29, development data)

Decision: the default (balanced) mode keeps deepset/roberta-base-squad2; cautious mode reads with
Recallic/recallic-reader (reader version 2, eval/results/reader_case_aug_v2) at -2.721 and, as before, runs the
answer verifier (cross-encoder/qnli-electra-base). Config: `recall.answer_check.cautious`.

Three cautious variants, recall.mode cautious, bge-small (files `<variant>_*.json`); update batches gemini_upd1-4
and the Gemini retrieval batches have all been looked at before, LoCoMo dev is the development split:

| cautious mode with | updates (120) c / w / d | Gemini answer match / false declines / traps declined | LoCoMo dev traps declined / real wrongly declined / F1 |
|---|---|---|---|
| original reader + verifier (until now) | 76 / 8 / 19 | 0.773 / 0.147 / 1.000 | 0.540 / 0.263 / 0.3404 |
| **Recallic reader + verifier (chosen)** | 91 / 9 / 13 | 0.840 / 0.107 / 0.933 | **0.561** / 0.253 / 0.3453 |
| Recallic reader, no verifier | 92 / 9 / 12 | 0.853 / 0.080 / 0.900 | 0.489 / 0.133 / 0.3798 |

The chosen variant declines the most LoCoMo trick questions and answers 15 more update questions correctly than the
previous cautious mode; it gives one more wrong update answer and lets 2 more of the 30 Gemini trick questions
through. Without the verifier it refuses far less but answers more trick questions, which does not suit a cautious
mode. Not yet confirmed on unseen data (next: gemini_upd5; LoCoMo test was used once today for reader v2 in
balanced mode).
