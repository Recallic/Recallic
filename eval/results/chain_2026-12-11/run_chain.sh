#!/bin/zsh
# dev-only: recall.chain on (everything else = current config) vs the mark_fold "on" arm (= current config)
cd /Users/ayishikdas/Projects/recallix
PY=.venv/bin/python; EMB=st:BAAI/bge-small-en-v1.5; OUT=eval/results/chain_2026-12-11; S=/private/tmp/claude-501/-Users-ayishikdas-Projects-recallix/817f4239-91dd-4505-90f8-b66051b326da/scratchpad/evals; L=/private/tmp/claude-501/-Users-ayishikdas-Projects-recallix/817f4239-91dd-4505-90f8-b66051b326da/scratchpad/chain/run
export RECALLIC_CONFIG=$L/config_chain.yaml
log() { echo "$(date '+%H:%M:%S') $*" >> $L/progress.log; }
log "mab"
for n in 1 2 3 4; do $PY eval/memoryagentbench/run_recallic.py $S/mab/set$n/data.json $OUT/mab_set${n}_chain fact > $L/mab_set$n.log 2>&1; log "set $n done"; done
log "updates"; $PY eval/updates_eval.py $OUT/updates_chain.json --embedder $EMB > $L/updates.log 2>&1
log "locomo"; $PY eval/benchmarks/locomo.py --data .phase6_data/locomo/locomo10.json --split dev --embedder $EMB --json $OUT/locomo_dev_chain.json > $L/locomo.log 2>&1
log done
