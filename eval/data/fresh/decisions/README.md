# Fresh decision batches (plain-text pick-up)

Written by Google Gemini from the task in PROMPT.md only (it never sees the rules in
backend/brain/features/decisions.py, the dev set or known misses), prompted by the project owner with one team per
batch. Messages and labels are **unedited**. Scored with:

    python eval/decisions_text_eval.py eval/data/fresh/decisions/gemini_dec<N>.jsonl --out eval/results/decisions/gemini_dec<N>.json

**Protocol:** each batch is scored once with the frozen rules; after its misses and wrong pick-ups have been looked
at it counts as development data, and rule changes motivated by it must be confirmed on a later batch.
`recall.decisions.from_text` stays off by default unless an unseen batch shows wrong pick-ups are rare (wrong answers
cost more than misses).

| Batch | Date | Team | Messages | SHA-256 | Status |
|---|---|---|---|---|---|
| (none yet; gemini_dec1 is the first unseen batch) | | | | | |

Development so far (eval/data/dev/decisions/text_dev.jsonl, written by Claude, a health-tech team; 100 messages,
44 decisions): 40 right, 0 wrong, 4 missed; 0 pick-ups in 12,721 personal-chat messages (LoCoMo and the other eval
sets). Result: eval/results/decisions/text_dev_2026-12-06.json.
