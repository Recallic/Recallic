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
| gemini_dec1 | 2026-12-06 | 14-person payments startup engineering team, Pune | 80 (35 decisions); the file also holds 4 lines of Gemini app status text above the messages, skipped by the scorer | `50c5566a5da9ad28886ab6662bd9bf2588e27af2893c242dada0827e9273836b` | scored once (rules as of 6 Dec): 1 right, 0 wrong, 34 missed (recall 0.03); misses looked at, so now **development data**; gemini_dec2 is the next unseen batch |

**gemini_dec1 finding:** the rules never picked up a wrong decision (0 of 45 near-misses) but caught 1 of 35 real
ones. They were fitted to one author's phrasing ("we decided to use X for Y"); the batch decides with "finalized X",
"locked in X", "going ahead with X", "adopted X", "swapped A to B", mostly without "we" or "for <subject>", and its
subjects are often not in the message at all. `recall.decisions.from_text` stays OFF. Result:
eval/results/decisions/gemini_dec1_2026-12-06.json.

Development so far (eval/data/dev/decisions/text_dev.jsonl, written by Claude, a health-tech team; 100 messages,
44 decisions): 40 right, 0 wrong, 4 missed; 0 pick-ups in 12,721 personal-chat messages (LoCoMo and the other eval
sets). Result: eval/results/decisions/text_dev_2026-12-06.json.
