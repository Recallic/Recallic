# More context for "Recallic + the AI" (conv-44, development; 1 Dec 2026)

Why: on conv-47, Recallic + the AI got 62 right per 100 against 81 for the whole conversation, and most misses were
the answer not being in the 10 memories passed (19) or Recallic declining (16). Owner's rule for replacing the main
bar: in the 70s right and under 10 wrong per 100 answerable questions.

Setup: `eval/bench/locomo_bench.py --split test --conversations 1 --more-context 20` (conv-44 is the first test
conversation, used here as development data), Gemini answers, gpt-4o-mini lenient grading, as in plain_numbers.

| Variant (conv-44, 123 answerable, 35 trick) | Right | Don't know | Wrong | Trick questions answered | Context tokens |
|---|---|---|---|---|---|
| Recallic + the AI (10 memories) | 77 | 34 | 12 | 0 | 652 |
| A: 20 memories, deep recall | 87 | 25 | 11 | 1 | 1,234 |
| B: A + declined recalls' memories passed as "possibly related" | 88 | 24 | 11 | 1 | 1,265 |
| Adaptive, retry on decline only (`recall.adaptive`, ../adaptive_conv44) | 78 | 33 | 12 | 0 | 695 |
| Whole conversation | 93 | 11 | 19 | 4 | 36,391 |

Per 100 answerable: A = 71 right, 9 wrong (11 of 123 = 8.9). A against the 10-memory default: 16 questions newly
right, 6 lost (near-miss details in the larger context, or "not mentioned").

Adaptive with a trust trigger, simulated from the recorded trust scores (a low-trust retry assumed to get A's
answer): trust below 0.7 gives 86 right, 11 wrong, 0 trick, but retries 124 of 158 questions, because trust scores
are low on this conversation. It saves little over always using A, so it is not the pick.

**Decision, written before the held-out run:** variant A (limit 20, deep recall; memories passed only when Recallic
answers), chosen on conv-44. It is run once on conv-47 (`--split test --conversations 2 --more-context 20`; conv-44
answers come from the cache). It replaces the main "Recallic + the AI" bar only if conv-47 gives at least 70 right
and fewer than 10 wrong per 100 answerable questions; otherwise it is shown separately and the owner decides.

## Held-out result: conv-47, run once (1 Dec 2026, `../more_context_conv47`)

| conv-47 (150 answerable, 40 trick) | Right | Don't know | Wrong | Trick answered |
|---|---|---|---|---|
| Recallic + the AI, 10 memories | 92 (61 per 100) | 51 | 7 (4.7) | 3 |
| **A: 20 memories, deep recall** | **96 (64)** | 42 | **12 (8.0)** | 1 |
| Whole conversation | 121 (81) | 12 | 17 (11.3) | 11 |

**A does not meet the rule on held-out data** (64 right per 100, needs 70s; wrong 8, under 10). The conv-44 gain
(+10 right of 123) shrank to +4 of 150, while wrong answers rose 7 -> 12 and trick questions answered fell 3 -> 1.
Per the decision above, the main bar stays the 10-memory default; A can be shown separately if the owner wants.
(The default row here, 61 per 100, differs from the published 62 by one question: same cached answers, regraded.)
