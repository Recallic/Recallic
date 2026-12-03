# Ranking for "Recallic + the AI" (1 Dec 2026)

Goal: the owner's bar for the main "Recallic + the AI" row, 70s right and under 10 wrong per 100 answerable
questions on held-out data (conv-47 now: 61 right, 4.7 wrong). The diagnosis (../bench_locomo/adaptive_conv44):
most misses are the evidence ranked 11th-50th, not the decline rule. Four ideas, all built off by default:

1. `recall.context_turns`: each served memory carries the message before / after it (for the AI; recall unchanged)
2. `recall.bridge`: LLM-free bridge hop: the last 2 of the 10 places the answer check reads go to candidates
   further down closest to the question plus the top results (`by: entities` needs a shared name; `by: meaning`)
3. `recall.rerank.first`: every recall re-ranks its top 50 with the cross-encoder before the answer check reads
4. the decline rule, re-checked on whatever wins

Development data only (LoCoMo dev, 999 questions; conv-44); one held-out run at the end.

## LoCoMo dev retrieval (balanced mode, no LLM)

| | recall@10 | multi-hop | Answerable wrongly declined (of 762) | Trick declined (of 237) | Recall time, 999 questions |
|---|---|---|---|---|---|
| current | 0.701 | 0.375 | 60 | 77 | 96 s |
| bridge, by entities | 0.706 | 0.392 | 50 | 75 | 117 s |
| bridge, by meaning | 0.707 | 0.396 | 51 | 74 | 122 s |
| **re-rank first** | **0.779** | **0.469** | **36** | 68 | 388 s |

Re-rank first: 24 answerable rescued against 9 trick questions answered (2.7 to 1), every category up (single-hop
0.812 -> 0.885, temporal 0.817 -> 0.904, open-domain 0.280 -> 0.330), recall@5 0.715. Costs about 4x recall time on
the Mac CPU (about 0.4 s per recall). The bridge is a small gain at a good ratio (about 10 for 3).

Re-rank first + bridge (by meaning): recall@10 0.780, 35 wrongly declined, 68 trick declined: the bridge adds
nothing once the re-ranker is on (`locomo_dev_rr_bridge.json`). Bridge stays off.

## conv-44 with the AI (development; Gemini answers, gpt-4o-mini lenient grading, as plain_numbers)

| conv-44 (123 answerable, 35 trick) | Right | Don't know | Wrong | Trick answered | Per 100 answerable |
|---|---|---|---|---|---|
| Recallic + the AI (current) | 77 | 34 | 12 | 0 | 63 right, 9.8 wrong |
| re-rank first | **84** | 27 | 12 | 0 | **68 right, 9.8 wrong** |
| variant A (20 memories, deep; failed held-out) | 87 | 25 | 11 | 1 | 71 right, 8.9 wrong |

`bench_conv44_rr`. Re-rank first + context turns (`bench_conv44_rr_ctx`) stopped at 14 questions on the Gemini
free tier's daily limit; it resumes from the cache after the reset.

## Neighbouring turns (`recall.context_turns`) with the AI (graded 3 Dec 2026)

Gemini answers, gpt-4o-mini lenient grading (plain_numbers), current defaults (re-rank first, 100 candidates).
conv-47 is held out, run once (answers 2-3 Dec, graded 3 Dec, grading spend $0.0035).

| Recallic + the AI | Right | Don't know | Wrong | Trick answered | Tokens per question |
|---|---|---|---|---|---|
| conv-44 (dev), current (`../bench_locomo/test_conv44_2026-12-02`) | 87 | 27 | 9 | 0 of 35 | 685 |
| conv-44, context turns (`test_conv44_ctx_2026-12-02`) | 89 | 27 | 7 | 0 of 35 | 1,285 |
| conv-47 (held out), current (`test_conv47_2026-12-02`) | 107 | 38 | 5 | 5 of 40 | 547 |
| conv-47, context turns (`test_conv47_ctx_2026-12-02`) | 110 | 34 | 6 | 4 of 40 | 1,049 |

Both together: right 194 -> 199, wrong 14 -> 13, trick answered 5 -> 4, for about 1.9x the tokens sent to the AI.
A small gain with no extra wrong answers; it doubles the user's LLM cost, so it stays off by default (opt-in).

## LoCoMo test (held out, run once): re-rank first, retrieval only

| | recall@10 | multi-hop | Answerable wrongly declined (of 778) | Trick declined (of 209) | Recall time |
|---|---|---|---|---|---|
| current (../index_key) | 0.659 | 0.363 | 70 (9.0%) | 66 (31.6%) | |
| **re-rank first** | **0.744** | **0.445** | **33 (4.2%)** | 59 (28.2%) | 337 s |

37 answerable rescued against 7 trick questions answered (5 to 1; dev 2.7 to 1). `locomo_test_rr.json`.

## LongMemEval_S, first 100 questions (fresh storage each; bge-small)

| | recall@10 | multi-session | single-session | Answerable wrongly declined | Unanswerable declined | Recall time |
|---|---|---|---|---|---|---|
| current (../index_key/lme100_base.json) | 0.804 | 0.420 | 0.984 | 9 of 94 | 4 of 6 | 25 s |
| re-rank first | **0.824** | **0.483** | 0.984 | 10 of 94 | 3 of 6 | 75 s |

Retrieval up again, but one more wrong refusal and one more unanswerable question answered (of only 6).

## Decision so far
Re-rank first improves ranking everywhere measured (LoCoMo dev and held-out test, LongMemEval) and, on LoCoMo,
rescues far more answerable questions than it answers trick ones (held-out 37 for 7). It still answers some trick
questions it used to decline (LoCoMo test +7 of 209, LongMemEval +1 of 6), so under the standing rule (a wrong
answer is worse than a refusal) it ships OFF by default; turning it on is the owner's call. Pending (Gemini free tier
daily limit): conv-44 with context turns, then one held-out AI run (conv 3) of the chosen combination.

## Mem0 head-to-head re-run with re-rank first (conv-47, held out; PROTOCOL.md amendment 7)

gpt-4o-mini answers and judges, as published; Mem0's 2026-11-24 answers reused unchanged. Spend $0.08.
`../mem0_comparison/conv-47-recallic-2026-12-01/`.

| conv-47, 190 questions | Accuracy, all | Answerable (150) | Trick declined (40) | vs Mem0 (paired, exact McNemar) |
|---|---|---|---|---|
| Recallic balanced, published (30 Nov) | 59.5% | 51.3% | 90.0% | 28 vs 29, p = 1.0 |
| **Recallic balanced + re-rank first** | **63.7%** | **57.3%** | 87.5% | 33 vs 26, p = 0.44 |
| deep recall + re-rank first | 66.3% | 58.7% | 95.0% | 33 vs 21, p = 0.13 |
| cautious + re-rank first | 64.7% | 57.3% | 92.5% | |
| cautious_lite + re-rank first | 64.7% | 57.3% | 92.5% | 33 vs 24, p = 0.29 |
| helpful + re-rank first | 64.7% | 59.3% | 85.0% | |
| Mem0 (24 Nov) | 60.0% | 50.0% | 97.5% | |

The default goes from a tie with Mem0 to ahead (+3.7 points overall, +7.3 on answerable questions), one more trick
question answered of 40. Not significant on one conversation.

## LongMemEval_S, all 500 questions (stored memories reused; current vs re-rank first on the same store)

| | recall@10 | multi-session | single-session assistant | single-session preference | single-session user | Answerable wrongly declined (of 470) | Unanswerable declined (of 30) | Recall time |
|---|---|---|---|---|---|---|---|---|
| current (`lme500_base.json`) | 0.777 | 0.626 | **0.821** | **0.794** | 0.984 | **46** | **13** | 139 s |
| re-rank first (`lme500_rr.json`) | 0.780 | **0.681** | 0.768 | 0.744 | 0.984 | 48 | 9 | 436 s |

## Our own retrieval sets (run_eval --only retrieval)

| | dev hit@1 | dev false abstain | test hit@1 | test hit@3 | test false abstain |
|---|---|---|---|---|---|
| current | 0.929 | 3.6% | 0.857 | 0.929 | 7.1% |
| re-rank first | 0.893 | 7.1% | 0.857 | 0.857 | 7.1% |

(dev 28 / test 14 answerable questions: each step is one question.)

## Verdict after the full re-run
Re-rank first is NOT better everywhere. On chat-style data (LoCoMo dev and test, the Mem0 head-to-head on conv-47)
it is a clear gain. On LongMemEval's full 500 it is flat on recall@10, worse on questions about what the assistant
said and on preferences, and declines 4 fewer of the 30 unanswerable questions (13 -> 9) with 2 more wrong refusals;
on our own small sets it is one question worse on dev and on test hit@3. The 100-question LongMemEval sample
(0.804 -> 0.824) did not show this. **The default stays off.** It remains an option (`recall.rerank.first`) for
conversation-style deployments, and the website keeps the 30 Nov figures.

## Re-rank first for conversations between people only (`recall.rerank.first: chat`)

Re-rank first only when at least half of the top 10 candidates were said by a named person (speaker recorded at
store time, not user / assistant / none). Defined by the kind of memory, not tuned on any score; LoCoMo test is
looked at a second time here (first: re-rank first everywhere, above).

| | current | re-rank first everywhere | **re-rank first, chat only** |
|---|---|---|---|
| LoCoMo dev recall@10 / wrongly declined (762) / trick declined (237) | 0.701 / 60 / 77 | 0.779 / 36 / 68 | **0.779 / 36 / 68** |
| LoCoMo test recall@10 / wrongly declined (778) / trick declined (209) | 0.659 / 70 / 66 | 0.744 / 33 / 59 | **0.744 / 33 / 59** |
| LongMemEval_S 500 recall@10 / wrongly declined (470) / unanswerable declined (30) | 0.777 / 46 / 13 | 0.780 / 48 / 9 | **0.777 / 46 / 13** |
| own dev hit@1 / false abstain | 0.929 / 3.6% | 0.893 / 7.1% | **0.929 / 3.6%** |
| own test hit@1 / hit@3 | 0.857 / 0.929 | 0.857 / 0.857 | **0.857 / 0.929** |

Chat only keeps the whole LoCoMo gain and is identical to current on LongMemEval and our own sets (their memories
are user / assistant turns or carry no speaker). Files: `*_rrchat.json`. Recall time unchanged where it does not fire.

**Default since 1 Dec 2026: `chat`.**

## Next ranking step: where the evidence is now, and three re-rank variants (1 Dec 2026, evening)

Diagnosis (LoCoMo dev, default config, no LLM): 36 of 762 answerable questions declined, and 91 more answered
with no evidence turn among the 10 served memories. Evidence position in the first ranking (before re-ranking),
over those 127: top 10: 31, ranks 11-50: 29, 51-100: 28, beyond 100 or not a candidate: 39.

Three variants on LoCoMo dev (`locomo_dev_{c100,l12,bgebase}.json`; current = `locomo_dev_rrchat.json`):

| LoCoMo dev | current (MiniLM-L-6, top 50) | re-rank top 100 | MiniLM-L-12, top 50 | bge-reranker-base, top 50 |
|---|---|---|---|---|
| recall@10 | 0.779 | **0.785** | 0.779 | 0.775 |
| multi-hop recall@10 | 0.469 | 0.476 | 0.459 | 0.476 |
| answerable wrongly declined (of 762) | 36 | 33 | 32 | 33 |
| trick questions declined (of 237) | 68 | 69 | 66 | 56 |
| recall time, 999 questions | 390 s | 511 s | 631 s | 2,099 s |

A stronger re-ranker does not help: bge-reranker-base (278M parameters) answers 12 more trick questions at 5x the
time; MiniLM-L-12 is flat. Re-ranking the top 100 is the only variant that passes the rule written before the run
(recall@10 up, wrongly declined not up, trick declined not down), so it got one held-out run.

LoCoMo test (held out, run once; `locomo_test_c100.json`, current = `locomo_test_rrchat.json`):

| LoCoMo test | current (top 50) | re-rank top 100 |
|---|---|---|
| recall@10 | 0.744 | **0.764** |
| multi-hop recall@10 | 0.445 | 0.467 |
| answerable wrongly declined (of 778) | 33 | 33 |
| trick questions declined (of 209) | 59 | 60 |
| recall time, 987 questions | 393 s | 625 s |

The rule is met on held-out data (a larger gain than on dev). The cost is recall time where re-ranking fires
(conversations between people): about 1.6x on this run. `recall.rerank.candidates` is also used by deep recall, so
changing the default changes deep recall too. Not changed yet: owner's decision.

## Evidence that never reaches the top 100, and declines with the evidence in hand (2 Dec 2026, early)

LoCoMo dev, current config (re-rank top 100), no LLM.

**Evidence below rank 100 or not a candidate (39 answerable questions).** About 16 are short replies that only make
sense after the message before them ("Three times a week; it keeps us on track.", "Alright, see you tomorrow!"),
about 12 are open-domain inference questions ("Would John be open to moving to another country?") that retrieval
cannot answer from one message, and 11 are not among the candidates at all. Two variants, same rule as above:

| LoCoMo dev | current (top 100, pool 200) | re-rank top 200 | candidate pool 400 |
|---|---|---|---|
| recall@10 | 0.785 | 0.788 | 0.787 |
| multi-hop recall@10 | 0.476 | 0.475 | 0.479 |
| answerable wrongly declined (of 762) | 33 | 31 | 29 |
| trick questions declined (of 237) | 69 | 66 | 67 |
| recall time, 999 questions | 511 s | 978 s | 612 s |

Both answer more trick questions (rule not met) for gains of 0.002-0.003; neither goes to the test split
(`locomo_dev_{c200,pool400}.json`). Deeper or wider re-ranking is exhausted.

**Declined although an evidence memory was among the 10 read (22 answerable questions).** In most the reader found
the right span on the evidence memory but with a low margin ("5K charity run for a homeless shelter" at -9.0, "loss,
identity, and connection" at -7.5, "the UK" at -6.8; threshold -2.7): long messages with several clauses score low.
In two, the reader was confident on the evidence (Matt Patterson +6.6, "10 years" +7.4) but the answer check's
other-people rule lowered the counted margin although the question's subject is the speaker of that memory; worth
checking for a bug before anything else. Not changed tonight.

## Two answer-check rules that reject right answers: fixes tried and rejected (2 Dec 2026)

The two confident, correct answers declined on LoCoMo dev (previous section) were each thrown out by a different rule:

- "Who performed at the concert at Melanie's daughter's birthday?" Melanie: "Thanks, Caroline! It was Matt Patterson,
  he is so talented! ... What's up with you?" (reader margin +6.6). The listener rule (`reject_non_statements`,
  `_about_the_listener`) reads the whole message: "you" and no "I/my" anywhere, so it is taken to be about Caroline.
- "How long was Max a part of John's family?" John: "... we had to say goodbye to Max ... 10 years" (+7.4). The
  subject-contrast check asks the question again with Maria's name; the reader finds the same span, so the memory is
  not taken as evidence about John.

Fixes, each tried on LoCoMo dev (`locomo_dev_fix{1,2,12}.json`):

| LoCoMo dev | current | fix 1: listener rule judges only the sentences holding the answer | fix 2: the asked person's own first-person message skips the swap test | both |
|---|---|---|---|---|
| recall@10 | 0.785 | 0.787 | 0.788 | 0.789 |
| answerable wrongly declined (of 762) | 33 | 31 | 31 | 30 |
| trick questions declined (of 237) | 69 | 60 | 68 | 59 |

Fix 1 answers 9 more trick questions. Fix 2 changed three questions: "10 years" now right; the Matt Patterson
question answered wrongly ("Melanie's fam", from another of her own messages); and the trick question "What type of
show did Joanna host ...?" answered "cooking" from Joanna's "Congrats on the cooking show, I'll definitely be tuning
in!" (Nate's show). Both rejected and removed from the code: on balance the current rules stop more wrong answers
than they cause.

## Reading long messages one sentence at a time: rejected (2 Dec 2026, afternoon)

Lead from the diagnosis above: in most answerable questions declined with an evidence memory among the 10 read, the
reader found the right span but scored it low inside a long multi-clause message. Tried: also read each sentence of a
message of 20+ words on its own (with its "[date] Speaker:" prefix) and keep the better reader result
(`locomo_dev_sent.json`; current = `locomo_dev_c100.json`).

| LoCoMo dev | current | sentence reading |
|---|---|---|
| recall@10 | 0.785 | 0.793 |
| answerable wrongly declined (of 762) | 33 | 25 |
| trick questions declined (of 237) | 69 | 54 |
| recall time, 999 questions | 511 s | 3,094 s |

8 answerable questions rescued against 15 more trick questions answered, at 6x the recall time: out of context, a
sentence makes the reader more confident on trick questions as well. Rejected; not kept in the code.

## Indexing short replies with the message before them: no effect (2 Dec 2026, afternoon)

Lead: about 16 of the 39 dev misses with evidence below rank 100 are short replies that only make sense after the
message before them. Tried `memory.index_key.previous`: a message of 12 words or fewer by a named person embedded
after the message stored just before it (within 60 minutes); stored text unchanged (`locomo_dev_prev.json`).

| LoCoMo dev | current | previous-message key |
|---|---|---|
| recall@10 | 0.785 | 0.786 |
| answerable wrongly declined (of 762) / trick declined (of 237) | 33 / 69 | 33 / 69 |

No measurable gain (re-ranking with the previous message, already on for conversations between people, covers most
of it). Not kept in the code.
