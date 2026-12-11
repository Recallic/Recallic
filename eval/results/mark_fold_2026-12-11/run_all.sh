#!/bin/zsh
# dev-only comparison of recall.supersede.mark_loose + recall.fold_duplicates (off vs on), one job at a time
cd /Users/ayishikdas/Projects/recallix
PY=.venv/bin/python; EMB=st:BAAI/bge-small-en-v1.5; OUT=eval/results/mark_fold_2026-12-11; S=/private/tmp/claude-501/-Users-ayishikdas-Projects-recallix/817f4239-91dd-4505-90f8-b66051b326da/scratchpad/evals
log() { echo "$(date '+%H:%M:%S') $*" >> $S/progress.log; }
for n in 1 2 3 4; do $PY eval/memoryagentbench/prepare_fresh.py eval/data/fresh/memoryagentbench/set$n.json $S/mab/set$n fresh$n >> $S/prep.log 2>&1; done
log prepared
for arm in off on; do
  export RECALLIC_CONFIG=$S/config_$arm.yaml
  log "updates $arm"; $PY eval/updates_eval.py $OUT/updates_$arm.json --embedder $EMB > $S/updates_$arm.log 2>&1
  log "mab $arm"
  for n in 1 2 3 4; do $PY eval/memoryagentbench/run_recallic.py $S/mab/set$n/data.json $OUT/mab_set${n}_$arm fact > $S/mab_set${n}_$arm.log 2>&1; done
  log "locomo $arm"; $PY eval/benchmarks/locomo.py --data .phase6_data/locomo/locomo10.json --split dev --embedder $EMB --json $OUT/locomo_dev_$arm.json > $S/locomo_$arm.log 2>&1
done
log done
