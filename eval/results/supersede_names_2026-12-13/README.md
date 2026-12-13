# recall.supersede loose rule: names with inner capitals (dev only, 2026-12-13)

Change (backend/brain/features/supersede.py): the loose rule's "names its subject" check also accepts a capital inside a
word anywhere in the shared start, the first word included ("R.E.M. originated in ...", "The iPad first went on sale in
..."). Before, only a word after the first that began with a capital counted, so these pairs were never linked and
the older value was neither dropped nor marked. A first word with only its leading capital still names nothing
("Thanks for the boost!"). The strict rule (used for dropping; recall.supersede.loose is false) is unchanged; the
change reaches recall.supersede.mark_loose and the chain/split loose rule.

Found in the stepwise-agent run (eval/results/stepwise_set5_2026-12-11): the two single-hop questions that went
correct -> wrong were these pairs, where Recallic's own answer was the older value.

Before = HEAD 0884ee29 in a separate worktree, after = the change; default config.yaml, embedder
st:BAAI/bge-small-en-v1.5, no LLM. Driver: run.sh (in the session scratchpad; commands below). Scoring:
`score_mab.py` (MemoryAgentBench substring match on Recallic's own answer).

## MemoryAgentBench fresh sets 1-5, own answer (`mab_own_answer_summary.json`)

| | correct | wrong | declined |
|---|---|---|---|
| single-hop (410), before | 316 | 66 | 28 |
| single-hop (410), after | 317 | 64 | 29 |
| multi-hop (370), before | 24 | 258 | 88 |
| multi-hop (370), after | 24 | 258 | 88 |

Changed questions (both set 5, where the gap was found, so not held out):
- fresh5_sh|21 "What is the release year of the iPad?" 1999 -> 1984 (wrong -> correct)
- fresh5_sh|2 "Where was R.E.M. formed?" Milan -> no answer (wrong -> declined; the newer fact is marked but ranks
  below the old one for this wording)

No question went to wrong.

## Updates dev set and LoCoMo dev

`updates_before.json` / `updates_after.json` and `locomo_dev_before.json` / `locomo_dev_after.json`: identical apart
from timings.

## Commands

    python eval/updates_eval.py OUT/updates_ARM.json --embedder st:BAAI/bge-small-en-v1.5
    python eval/memoryagentbench/run_recallic.py PREPARED/setN/data.json OUT/mab_setN_ARM fact
    python eval/benchmarks/locomo.py --data .phase6_data/locomo/locomo10.json --split dev --embedder st:BAAI/bge-small-en-v1.5 --json OUT/locomo_dev_ARM.json
    python score_mab.py PREPARED OUT
