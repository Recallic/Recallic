# Fresh update scenarios (independently written)

Written by Google Gemini from a task description only (no rules, test sets or known gaps), prompted by the project
owner with one persona (a 34-year-old product manager in Hyderabad). Same format and scoring as
eval/data/dev/updates (eval/updates_eval.py --data ...). Messages, questions and answer keys unedited.

| Batch | Date | Scenarios | Answer-key check | SHA-256 |
|---|---|---|---|---|
| gemini_upd1 | 2026-11-28 | 30 (12 update, 9 both_true, 9 unrelated) | every value appears verbatim in a message; no expected value overlaps a forbidden one | `e3e0c70d16c5102d88d8c6db817e5432d73aa04a496ab4f2014cc23344096485` |
| gemini_upd2 | 2026-11-28 | 30 (12 update, 9 both_true, 9 unrelated); persona: a 58-year-old retired bank officer in Pune | same checks, all pass | `bf21afeabea21fe6891410f9f64d0efba2f344c4928d16e62bbe3d8f11481db1` |
| gemini_upd3 | 2026-11-28 | 30 (12 update, 9 both_true, 9 unrelated); persona: a 26-year-old resident doctor in Delhi | same checks, all pass | `b9bca78bc8e41009948d9d9c9eb5d3ec9624a9e7aa31012bfd1d3526d367d6dc` |
| gemini_upd4 | 2026-11-29 | 30 (12 update, 9 both_true, 9 unrelated); persona: a 41-year-old school teacher in Kolkata | same checks, all pass | `431b3161c8d97265da4b40b1ee00d2cf9c580ba29eb76b090596f99f09d4fb3f` |
| gemini_upd5 | 2026-11-29 | 30 (12 update, 9 both_true, 9 unrelated); persona: a 29-year-old software engineer in Bangalore | same checks, all pass | `8b9f0d1e1abb8c4ddda3560d8e169c0b322219d3e770e28baa84a1b7a7d1737a` |
| gemini_upd6 | 2026-11-29 | 30 (12 update, 9 both_true, 9 unrelated); persona: a 52-year-old shop owner in Chennai | same checks, all pass | `d88a2dd196eb78dc95681b5547a82dee59446c6f501e5f2b70ccea9cfb2c4b3c` |
| gemini_upd7 | 2026-11-30 | 30 (12 update, 9 both_true, 9 unrelated); persona: a 23-year-old college student in Jaipur | same checks, all pass | `c14703229ce3650e30b9e078ccf1d2f33357672806eb0fde28065bea2a9afae2` |
| gemini_upd8 | 2026-12-01 | 30 (12 update, 9 both_true, 9 unrelated); persona: a 45-year-old nurse in Kochi | same checks, all pass | `f5497e4e978d2d1ee97ac6b4619ecb8b0295d6799380ab0a7a67a5306eadb79d` |

Protocol: a batch is scored once with the frozen code; after its failures have been looked at it counts as development
data, and fixes motivated by it must be confirmed on a later batch. gemini_upd1, gemini_upd2 and gemini_upd3 are now
development data (looked at 2026-11-28). gemini_upd4 was scored once on 2026-11-29 (current reader vs reader
version 2; eval/results/update_set_fresh/upd4) and is now development data. gemini_upd5 was scored once on 2026-11-29 (balanced vs two cautious variants;
eval/results/update_set_fresh/upd5) and is now development data. gemini_upd6 was scored once on 2026-11-29 (both modes, attribution rule on and off;
eval/results/update_set_fresh/upd6) and is now development data. gemini_upd7 was scored once on 2026-11-30 (update classifier off vs on;
eval/results/update_classifier) and is now development data. gemini_upd8 was scored once on 2026-12-01 (update
classifier off, v1, v2; eval/results/update_classifier/v2) and is now development data; gemini_upd9 is the next unseen batch.
