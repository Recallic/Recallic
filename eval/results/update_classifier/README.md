# Update classifier (research roadmap step 6)

Does a later message REPLACE the fact a question asks about? Recall's "updates beat originals" step
(`backend/brain/memory/updates.py` promote_updates) only recognises an update when the later message carries a change
word ("instead", "switched to", "rescheduled"). The classifier reads the question and both messages and scores it, so an
update can count without such a word. Setting: `recall.updates.classifier` in `config.yaml`, **off by default**.

## Model

`cross-encoder/nli-deberta-v3-base` fine-tuned on 2,997 pairs written by open-weight models
(`training/update_classifier/generate.py`: gpt-oss-120b and qwen3.8-27b) plus a reversed copy of every "replaces" pair
(3,865 training examples, 3 epochs, 4 minutes on a Kaggle T4; `training/update_classifier/kaggle_update_classifier.ipynb`).
10% of personas held out. About 15-20 ms per pair on a laptop CPU. Full training metrics: `training_metrics.json`.

| Classifier alone (first vs last message) | n | accuracy | "replaces" precision | "replaces" recall |
|---|---|---|---|---|
| Held-out personas (same generator models) | 385 | 0.99 | 0.99 | 0.97 |
| Gemini batches 1-6 (other model family, never trained on) | 180 | 0.92 | 0.98 | 0.82 |
| **Gemini batch 7 (unseen; scored once)** | 30 | 0.87 | **1.00** | 0.67 |
| Untrained head (for reference), batches 1-6 | 180 | 0.41 | 0.40 | 0.97 |

Scores are almost all near 0 or 1: cut-offs 0.5, 0.8 and 0.95 give the same results end to end. The shipped
`threshold` is 0.8.

## In recall (end to end, balanced mode, bge-small)

`eval/updates_eval.py`: the top-level answer is correct, wrong (contains the outdated or someone else's value),
declined or other.

| | Classifier | correct | **wrong** | declined | other |
|---|---|---|---|---|---|
| Gemini batches 1-6 (180; development: the question guard below was set on them) | off | 112 | **15** | 31 | 22 |
| | on | 112 | **11** | 35 | 22 |
| **Gemini batch 7 (30; unseen, scored once with frozen code)** | off | 17 | **6** | 6 | 1 |
| | on | 17 | **5** | 7 | 1 |

On both, the classifier turns wrong answers (the outdated value) into refusals and loses no right answer. It does not
yet turn them into right answers: the outdated memory's answer is held back, but the reader often does not accept the
new value in the later message ("tiger force agency", "sharma auto clinic").

No change elsewhere:

| Set | Classifier off | Classifier on |
|---|---|---|
| Development update set (39) | 33 correct, 0 wrong | same |
| Development retrieval set (`run_eval --split dev`) | hit@1 0.93, answer 0.93 | same |
| Fresh retrieval set (`--split fresh`, 75 + 30 traps) | hit@1 0.84, answer 0.80 | hit@1 0.83, answer 0.77 (one right answer becomes a refusal) |
| LoCoMo dev retrieval (999 questions) | recall@10 0.701; traps declined 32.5%; answerable declined 7.9% | identical |
| LoCoMo dev answers (`locomo_dev_answers.json`) | answer F1 0.372, 698/762 answered, 159 traps answered | identical; the classifier fired on 2 questions, 0 answers changed |

Cost: recall is slower (LoCoMo dev: 99 s -> 317 s for 999 questions on CPU), and the model is 738 MB.

## Question guard (set on development data)

`questions: not_history` (default when enabled): the classifier is not used for questions about the past ("Who WAS
the attending physician?", "What medicine DID I order for Ma?"). Without it, on the development sets: two false
alarms on the fresh set ("Who was the attending physician in the burn ICU?") and a right answer lost on batches 1-6
(a message about Baba's medicine read as replacing Ma's). `now` (first-person questions about the present only) is
stricter: batches 1-6 wrong 15 -> 13.

## What it misses

Every miss on batch 7 and almost every miss on batches 1-6 is the same kind: the new value simply appears, with no
word saying the old one ended ("taking jaipur metro from mansarovar ...", "subscribed to marwar tiffin center",
"joined chisel fitness"). The three wrong answers left on batch 7 are exactly these. More training pairs of that kind
are the next step; more "other person" pairs with family words (Ma, Baba, Papa) would cover the one false alarm seen
on batches 1-6.

## Decision

Off by default. It removes wrong answers without losing right ones on two independent sets, but the gain is small
(1 of 30 on unseen data) for a 738 MB model and ~3x slower recall. Worth turning on where a stale answer is costly and
latency is not; worth shipping by default once it also catches implicit updates.

## Reproduce

```
# model: training/update_classifier/kaggle_update_classifier.ipynb (Kaggle GPU), unpack to a folder
# variant config: copy config.yaml, set recall.updates.classifier.enabled: true and model: <folder>
RECALLIC_CONFIG=variant.yaml python eval/updates_eval.py out.json --data eval/data/fresh/updates/gemini_upd7.jsonl
```
