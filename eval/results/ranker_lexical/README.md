# Ranker with the lexical weight halved, end to end (2026-11-29, development data)

Follow-up to eval/results/ranker_multihop. `eval/ranker_variant.py` builds the shipped ranker with its lexical weight
x1.0 and x0.5 and refits each one's decline threshold the way the shipped one was fitted (out-of-fold, shipped lam,
5% of answerable dev queries declined). x1.0 reproduces the shipped threshold (0.0360 vs 0.0359) and CV hit@5
(0.8116). x0.5: threshold 0.0120, CV hit@5 0.8164, out-of-fold unanswerable declined 24.6% (x1.0: 26.3%).
Loaded with `RECALLIC_RANKER_MODEL=<file>` (balanced mode, bge-small, live reader threshold).

| | dev scenarios hit@1 / declines ok | Gemini hit@1 / answer match / false declines / traps declined | updates (90) c / w / d | LoCoMo dev recall@10 / traps declined / real wrongly declined / F1 |
|---|---|---|---|---|
| x1.0 (shipped) | 0.929 / 1.0 | 0.840 / 0.800 / 0.120 / 0.933 | 57 / 5 / 16 | 0.7008 / 0.325 / 0.079 / 0.3758 |
| x0.5 | 0.929 / 1.0 | **0.867 / 0.827 / 0.093** / 0.933 | 57 / 5 / 16 | 0.6928 / **0.295** / 0.068 / 0.3759 |

LoCoMo dev by category (x1.0 -> x0.5): recall@10 multi-hop 0.375 -> 0.389, temporal 0.817 -> 0.811,
open-domain 0.280 -> 0.292, single-hop 0.812 -> 0.794; answer F1 multi-hop 0.220 -> 0.237, single-hop 0.395 -> 0.384.

Reading: better on the Gemini texting batches (more right, fewer wrongly declined, traps unchanged) and on
multi-hop, but on LoCoMo it declines 3 points fewer trick questions (about 7 of 237 more answered), and single-hop
recall drops. The ranking gain from the analysis is real, but with its refitted threshold the variant trades trick
answers for real answers, so it is **not** applied. Next: refit the whole ranker (e.g. group_weighting="equal", so
the LoCoMo conversations count as much as our short dev scenarios) instead of scaling one weight by hand.

## Whole ranker refitted with group_weighting="equal"

`eval/ranker_variant.py ... --refit equal`: fit_model_cv on the same data with every group (each dev scenario and
each LoCoMo conversation) weighted the same. CV chose lam 4033 (a much stronger pull to the prior): semantic 3.59,
lexical 0.85 (shipped 12.99 and 4.04); threshold 0.2320. Its CV figures are group-averaged, so they are not
comparable with the shipped fit's pooled ones.

| | dev scenarios hit@1 | Gemini hit@1 / answer match / false declines / traps declined | updates c / w / d | LoCoMo dev recall@10 / traps declined / real wrongly declined / F1 |
|---|---|---|---|---|
| shipped | 0.929 | 0.840 / 0.800 / 0.120 / 0.933 | 57 / 5 / 16 | 0.7008 / 0.325 / 0.079 / 0.3758 |
| refit, equal | 0.929 | 0.827 / 0.773 / 0.120 / 0.967 | 57 / 5 / 16 | 0.6754 / **0.194** / 0.058 / 0.3428 |

Worse: on LoCoMo it declines 13 points fewer trick questions and answer F1 falls 0.033. Not applied.

Conclusion of both variants: the ranker's score both orders memories and decides declines (its threshold). A
weighting that orders better (lexical x0.5) also lets more trick questions through at a threshold fitted the same
way. Better ordering and the decline decision need to be separated: the learned decline calibrator (roadmap step 2)
can make the decision from several signals, so the ranker can be tuned for order alone.
