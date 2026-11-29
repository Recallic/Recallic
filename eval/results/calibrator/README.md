# Learned decline calibrator, offline study (2026-11-29, development data)

Research roadmap step 2 (Kamath, Jia, Liang 2020). `eval/calibrator_study.py .phase6_data/locomo/locomo10.json
eval/results/calibrator --no-question-features`: recall with the reader's decline threshold open, on our dev retrieval
scenarios and the 5 LoCoMo dev conversations (shipped ranker, bge-small, balanced). Signals per question: reader
margins (counted, best, second), answer length, memories answered from, top ranker score and gap, top semantic /
lexical / entity scores. Logistic regression, leave-one-group-out (each conversation / scenario held out in turn).

Labels decide the conclusion:

* **Evidence labels** (answer from a marked evidence memory = 1, trick question = 0; everything else left out): the
  calibrator looked much better (LoCoMo: trick questions declined 53.2% vs 41.8% at a similar evidence-answer rate).
* **Correctness labels** (LoCoMo token F1 of the answer vs gold >= 0.5 = right; trick question or F1 0 = wrong;
  912 questions): the decision that matters. Out-of-fold, at the same share of right answers kept:

| right answers kept | reader margin alone (today): traps / wrong answers declined | calibrator: traps / wrong declined |
|---|---|---|
| 95% (live policy) | **146** / 245, **119** / 332 | 134 / 245, 91 / 332 |
| 90% | **170**, **156** | 162, 139 |
| 85% | 178, 170 | **186**, **172** |
| 80% | 184, 179 | **197**, **205** |

Threshold-free AUC (right vs wrong): reader margin 0.809, calibrator 0.839 (0.889 with question-shape signals, which
are likely LoCoMo quirks: "when" questions are rarely trick questions there).

Reading: with these signals the calibrator ranks answers better overall but **not at the strict end where the live
policy sits**: at 95% and 90% the reader margin alone declines more wrong answers. It only wins at 85% and below,
which is cautious-mode territory. Not applied. The earlier "53% vs 42%" came from evidence labels, which reward
answering from the marked message rather than answering correctly. Next: give it information the reader margin
lacks (the NLI verifier's score for the answering memory, roadmap step 7) and test it as cautious mode's decision.
