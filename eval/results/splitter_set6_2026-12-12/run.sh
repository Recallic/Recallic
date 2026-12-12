#!/bin/zsh
# Amendment 7: fresh set 6, own answer, recall.split off (current config) vs on (splitter v3). Each arm once.
cd /Users/ayishikdas/Projects/recallix
PY=.venv/bin/python; OUT=eval/results/splitter_set6_2026-12-12; L=${1:?scratch dir}
log() { echo "$(date '+%H:%M:%S') $*" >> $L/progress.log; }
$PY eval/memoryagentbench/prepare_fresh.py eval/data/fresh/memoryagentbench/set6.json $L/mab fresh6 > $L/prep.log 2>&1
log prepared
HF_HUB_OFFLINE=1 $PY eval/memoryagentbench/run_recallic.py $L/mab/data.json $OUT/mab_set6_off fact > $L/mab_off.log 2>&1
log "off done"
HF_HUB_OFFLINE=1 RECALLIC_SPLIT=1 RECALLIC_SPLIT_MODEL=$HOME/.recallic/models/splitter-v3 \
  $PY eval/memoryagentbench/run_recallic.py $L/mab/data.json $OUT/mab_set6_on fact > $L/mab_on.log 2>&1
log "on done"
log done
