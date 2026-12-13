# recall.nested_guard: no top-level answer to a nested question when no chaining is on (dev only, 2026-12-13)

Change: with recall.split and recall.chain both off (the default), a question whose wording chains facts ("Who founded
the company that developed X?") gets no top-level answer. One memory can only give the middle of the chain or a
guess. Status and served memories are unchanged; the receipt's `answer_check.answer_withheld` says to recall one step
at a time. Detector: `chain.nested`, recall.chain's descriptor rule without the possessive form ("Caroline's plans"
is mostly one fact in chats). Code: backend/brain/features/chain.py, recall_engine._nested_guard. ON in config.yaml.

Why: Recallic's own answer on multi-hop questions was wrong 447 times of 610 (fresh sets 1-7) by default.

Off = HEAD with the supersede change (sets 1-5: the "after" arm of eval/results/supersede_names_2026-12-13; sets 6-7
run here), on = the change. Default config.yaml, embedder st:BAAI/bge-small-en-v1.5, no LLM. All data here is
development data; the detector's wording was checked against the questions of all seven sets and LoCoMo.

## MemoryAgentBench fresh sets 1-7, Recallic's own answer (`mab_own_answer_summary.json`, `score_mab.py`)

| | correct | wrong | declined |
|---|---|---|---|
| single-hop (530), off | 420 | 74 | 36 |
| single-hop (530), on | 410 | 73 | 47 |
| multi-hop (610), off | 35 | 447 | 128 |
| multi-hop (610), on | 4 | 44 | 562 |

Per question, off -> on: multi-hop 403 wrong -> declined, 31 correct -> declined; single-hop 1 wrong -> declined,
10 correct -> declined (mostly set 6's "Quick question: ..." / "Tell me, ..." openings, and "the city of Doha",
"the release year of the iPad"). No question went to wrong.

## Updates dev set

`updates_on.json` identical to the off run (`../supersede_names_2026-12-13/updates_after.json`) apart from timings.

## LoCoMo dev, own answer (`locomo_own_answer.py`, `locomo_own_answer_off.json` / `_on.json`)

Status counts identical (897 CONSISTENT, 102 ABSTAINED of 999), so retrieval and declines are unchanged. Own answer
withheld on 35 questions: 7 adversarial (unanswerable) ones, and 28 answerable ones, of which 13 had token-F1 0 and
12 had F1 >= 0.5. Own-answer F1 over answerable questions 0.4287 -> 0.4150.

## Commands

    python eval/memoryagentbench/run_recallic.py PREPARED/setN/data.json OUT/mab_setN_ARM fact
    python eval/updates_eval.py OUT/updates_on.json --embedder st:BAAI/bge-small-en-v1.5
    python eval/results/nested_guard_2026-12-13/locomo_own_answer.py .phase6_data/locomo/locomo10.json OUT/locomo_own_answer_ARM.json
    python eval/results/nested_guard_2026-12-13/score_mab.py PREPARED
