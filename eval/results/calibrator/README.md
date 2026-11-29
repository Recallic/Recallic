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

## With the answer verifier as a signal (roadmap step 7)

`eval/calibrator_study.py ... --no-question-features` now also scores the memories the reader answered from with
the cautious-mode verifier (cross-encoder/qnli-electra-base, "<speaker> said: <message>"): its logit for the
answer's memory and the best of the top 3 (rows_shipped_with_verifier.json, study_shipped_with_verifier_*.json).
Equal share of right answers kept, thresholds on pooled out-of-fold scores (335 right, 245 traps, 332 wrong):

| right kept | reader margin: traps / wrong declined | verifier alone | calibrator without verifier | calibrator with verifier |
|---|---|---|---|---|
| 95% | **146 / 119** | 29 / 29 | 134 / 91 | 137 / 108 |
| 90% | **170 / 156** | 42 / 40 | 162 / 139 | 166 / 144 |
| 85% | 178 / 170 | 46 / 49 | 186 / 172 | 184 / 178 |
| 80% | 184 / 179 | 55 / 65 | 197 / 205 | **200 / 203** |

A two-step rule (reader margin AND verifier, both cut-offs chosen out of fold to keep the target share of right
answers) picks no verifier cut-off at all and matches the reader margin alone (95%: 149 / 122 both). On LoCoMo dev
the verifier adds no information beyond the reader's own margin.

Consequence for cautious mode: on LoCoMo dev, a stricter reader cut-off alone at the same refusal rate as cautious
mode (26.3% of real questions declined) declines 63.7% of trick questions; cautious mode with the verifier, end to
end, 54.0%. The simulation reproduces the live setting (cut-off -2.82: 8.0% / 31.6% vs 7.9% / 32.5% end to end).
Caveat: thresholds fitted on LoCoMo have not transferred to texting-style data before (the verifier declined 30/30
Gemini traps); a stricter-threshold cautious mode must be checked on the Gemini and update batches first.
