# Questions that name a relative time (9 Dec 2026)

Before this change, "Where did I live two months ago?" was declined (found in the 0.1.8 smoke test). Only years
("2 years ago") were understood. `as_of.parse` now also reads:
- "N days/weeks/months/years ago" or "back" ("a few weeks back", "about 3 months ago");
- "last week", "last month";
- "last <month>";
- "in <month>" with no year. This one needs a looking-back question ("did / was / were"), so "Where will I live in
  March?" is not read as last March. Only full month names count, so "may" the verb is never a month.

Rules only; the question parser is the only code that changed.

| Data | Result |
|---|---|
| As-of sets 1-9, dev, dev2, future, future2 (`now/`) | identical to this morning's runs, 0 questions changed |
| Update scenarios + Gemini upd1-8 | identical |
| LoCoMo dev | identical: recall@10 0.7854, 33/760 wrongly declined, 69/237 traps declined |
| New dev set `eval/data/dev/as_of/scenarios_relative_q.jsonl` (4 scenarios, 8 q, written by me) | 2 / 1 / 4 / 1 -> **4 / 0 / 1 / 3** (correct / wrong / declined / other) |

None of the existing sets asks with these forms, so "identical" shows the change breaks nothing. Only the small set
above shows it working.

The 3 "other" answers are reader misses, not dates:
- "BFSI unit" is the right memory but the wrong part of it; the expected answer was Infosys.
- "Where am I moving to?" answers Kochi, as it did before this change.

No held-out set yet. This change only reads questions, so it gets checked alongside the next held-out as-of set.
