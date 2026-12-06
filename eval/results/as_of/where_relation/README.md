# "Where do I work?" answered with a city (2026-12-06)

Found while dogfooding: with "I worked at Infosys for three years.", "I moved to Pune yesterday" and "I joined Zoho
last week!" stored, Recallic alone answered "Where do I work?" with **Pune**. Fixed in `features/query.py` ("where" next
to a job word asks for the employer, not a location) and `recall.answer_check.relation_conflict` (in a "where" question,
a location fact does not answer while another memory has the asked relation). Protocol: amendments 12-13 of
eval/mem0_comparison/PROTOCOL.md. Recallic alone, no LLM; before = commit 4d4ba75e.

| Data | before (correct / wrong / declined of n) | after |
|---|---|---|
| The dogfooding case | "Where do I work?" Pune (wrong); "Where am I working now?" Pune (wrong) | Zoho; declined |
| As-of dev + fresh sets 1-5 (development), 437 questions (`dev/`) | 317 / 49 / 62 | identical |
| LoCoMo dev, 999 questions (`dev/locomo_dev_*`) | recall@10 0.784, 33 wrongly declined, 69 / 237 traps declined | identical |
| Fresh set 5, 87 questions, first version of the guard (`set5_*`) | 58 / 15 / 10 | 57 / 15 / 11 (Razorpay lost; led to amendment 13) |
| Fresh set 6, 90 questions, final version, run once (`set6_*`) | 52 / 6 / 25 | identical |

No answer got worse with the final version; no gain was measured beyond the case itself, because none of these sets
contains it.
