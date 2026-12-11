#!/bin/zsh
# Amendment 6: fresh set 5, own answer, recall.chain on (current config) vs off. Each arm once.
cd /Users/ayishikdas/Projects/recallix
PY=.venv/bin/python; OUT=eval/results/chain_set5_2026-12-11; L=/private/tmp/claude-501/-Users-ayishikdas-Projects-recallix/817f4239-91dd-4505-90f8-b66051b326da/scratchpad/set5
log() { echo "$(date '+%H:%M:%S') $*" >> $L/progress.log; }
$PY eval/memoryagentbench/prepare_fresh.py eval/data/fresh/memoryagentbench/set5.json $L/mab fresh5 > $L/prep.log 2>&1
log prepared
for arm in on off; do
  RECALLIC_CONFIG=$L/config_$arm.yaml $PY eval/memoryagentbench/run_recallic.py $L/mab/data.json $OUT/mab_set5_$arm fact > $L/mab_$arm.log 2>&1
  log "$arm done"
done
log done
