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

## Cautious without the verifier, stricter reader cut-off (strict_threshold/)

Follow-up to eval/results/calibrator (the verifier adds nothing over the reader margin on LoCoMo dev). Cautious mode
with Recallic's reader, verifier off (`recall.answer_check.cautious.verify: false`), cut-off swept (development data):

| cautious mode | updates (120) c / w / d | Gemini answer match / false declines / traps declined | LoCoMo dev traps declined / real wrongly declined / F1 |
|---|---|---|---|
| Recallic reader + verifier @ -2.721 (current) | 91 / 9 / 13 | 0.840 / 0.107 / 0.933 | 0.561 / 0.253 / 0.3453 |
| no verifier @ -1 | 88 / 10 / 15 | 0.840 / 0.093 / 0.967 | 0.587 / 0.188 / 0.3727 |
| **no verifier @ 0** | 87 / 9 / 17 | 0.813 / 0.133 / 0.967 | **0.612 / 0.222 / 0.3725** |
| no verifier @ 1 | 82 / 11 / 20 | 0.787 / 0.173 / 0.967 | 0.641 / 0.243 / 0.3725 |
| no verifier @ 2 | 78 / 11 / 25 | 0.747 / 0.227 / 0.967 | 0.692 / 0.285 / 0.3630 |

At 0, against the current cautious mode: the same 9 wrong update answers, one more Gemini trick question declined
(29 vs 28 of 30), 5 points more LoCoMo trick questions declined while refusing fewer real LoCoMo questions, and a
higher F1; it refuses more on the texting data (updates 17 vs 13 declined, Gemini false declines 0.133 vs 0.107).
No second model per recall. Not applied; the cut-off is chosen on these sets, so it needs an unseen batch (gemini_upd5).

## Unseen batch gemini_upd5 (scored once, 2026-11-29) and the switch

`eval/updates_eval.py --data eval/data/fresh/updates/gemini_upd5.jsonl` (eval/results/update_set_fresh/upd5/):

| | correct | wrong | declined | other |
|---|---|---|---|---|
| balanced (original reader) | 18 | 4 | 7 | 1 |
| cautious, Recallic reader + verifier @ -2.721 | 17 | 7 | 4 | 2 |
| **cautious, Recallic reader @ 0, no verifier** | 17 | 5 | 6 | 2 |

The candidate beats the cautious mode it replaces (2 fewer wrong: it declines "gateron red" and "airtel 5g", which
the other answered with the outdated value), so cautious mode switched to it (`threshold: 0.0`, `verify: false`).
It is not safer than balanced on update scenarios: Recallic's reader answered "lenovo thinkpad" (outdated laptop)
and "garmin forerunner 265" (Sameer's watch), which balanced got right; balanced answered the outdated gym. Three
wrong answers are shared by every mode, all another person's value: "manyata" (Neha's office), "9pm" (Vikram's
workout), "backup secondary" (Aditya's on-call). Attribution is the next fix for every mode.
