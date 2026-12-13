# recall.nested_guard on public data, first run (2026-12-13/14)

The change (eval/results/nested_guard_2026-12-13): with recall.split and recall.chain off, a question whose wording
chains facts gets no top-level answer from Recallic; status and served memories are unchanged. It was built on the
fresh MemoryAgentBench sets 1-7 and LoCoMo dev. Neither dataset below was used to build or tune it; this is its
first run on them. Off and on differ only in `recall.nested_guard.enabled` (config.yaml as committed otherwise),
embedder st:BAAI/bge-small-en-v1.5, no LLM. Scored: Recallic's own (top-level) answer.

## MemoryAgentBench FactConsolidation (`summary.json`, `score.py`)

Data: Hugging Face `ai-hyz/MemoryAgentBench`, revision `7ea066982b140a19337e17e60d45d4076e042faf`,
`data/Conflict_Resolution-00000-of-00001.parquet`; sets factconsolidation_{sh,mh}_{6k,32k,64k,262k}, one fact per
message (`eval/memoryagentbench/prepare.py`, arm `fact`). Benchmark sub-EM scoring.

| | correct | wrong | declined |
|---|---|---|---|
| multi-hop (400), off | 26 | 306 | 68 |
| multi-hop (400), on | 0 | 39 | 361 |
| single-hop (400), off | 376 | 21 | 3 |
| single-hop (400), on | 361 | 21 | 18 |

Per question, off -> on: multi-hop 267 wrong -> declined, 26 correct -> declined; single-hop 15 correct -> declined.
No question went to wrong.

The 15 single-hop losses are two templates the detector reads as nested: "What is the name of the current head of the
X government?" and "Which city is the headquarter of X located in?". A fix shaped on them would make any later run on
this data tuned, so the numbers above (first run) are the ones to quote; a fix must be judged on other data.

## LoCoMo test split (`locomo_test_off.json`, `locomo_test_on.json`)

Data: locomo10.json (snap-research/locomo), the 5 test conversations of eval/benchmarks/locomo.py's split, 987
questions. Script: eval/results/nested_guard_2026-12-13/locomo_own_answer.py with `test`.

- Status counts identical (893 CONSISTENT, 94 ABSTAINED): retrieval and declines unchanged; no other answer changed.
- Own answer withheld on 54 questions: 8 adversarial (unanswerable; answers given to them 149 -> 141) and 46
  answerable, of which 21 had token-F1 0 and 17 had F1 >= 0.5 (mean 0.347).
- Own-answer F1 over answerable questions 0.4340 -> 0.4134.

## Commands

    hf download ai-hyz/MemoryAgentBench data/Conflict_Resolution-00000-of-00001.parquet --repo-type dataset --revision 7ea066982b140a19337e17e60d45d4076e042faf --local-dir RAW
    MAB_SETS=factconsolidation_sh_6k,...,factconsolidation_mh_262k MAB_ARMS=fact uvx --with pyarrow --with tiktoken --with nltk python eval/memoryagentbench/prepare.py RAW/data/Conflict_Resolution-00000-of-00001.parquet PREP
    RECALLIC_CONFIG=config_ARM.yaml python eval/memoryagentbench/run_recallic.py PREP/data.json OUT/mab_ARM fact
    RECALLIC_CONFIG=config_ARM.yaml python eval/results/nested_guard_2026-12-13/locomo_own_answer.py .phase6_data/locomo/locomo10.json OUT/locomo_test_ARM.json test
    python score.py PREP/data.json

config_ARM.yaml = config.yaml with `recall.nested_guard.enabled` false (off) or true (on).
