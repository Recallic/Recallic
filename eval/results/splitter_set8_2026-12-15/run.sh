#!/bin/zsh
# Amendment 9: fresh set 8 (GPT-worded), own answer. Arms: A default (guard on, split off), B guard off split off,
# C split on (v5 ONNX, same weights as splitter.RELEASE). Each arm once.
cd /Users/ayishikdas/Projects/recallix
PY=.venv/bin/python; OUT=eval/results/splitter_set8_2026-12-15; L=${1:?scratch dir}
log() { echo "$(date '+%H:%M:%S') $*" >> $L/progress.log; }
$PY eval/memoryagentbench/prepare_fresh.py eval/data/fresh/memoryagentbench/set8.json $L/mab fresh8 > $L/prep.log 2>&1
log prepared
HF_HUB_OFFLINE=1 $PY eval/memoryagentbench/run_recallic.py $L/mab/data.json $OUT/mab_set8_A_default fact > $L/A.log 2>&1
log "A done"
HF_HUB_OFFLINE=1 RECALLIC_CONFIG=$OUT/config_guard_off.yaml \
  $PY eval/memoryagentbench/run_recallic.py $L/mab/data.json $OUT/mab_set8_B_guard_off fact > $L/B.log 2>&1
log "B done"
HF_HUB_OFFLINE=1 RECALLIC_SPLIT=1 RECALLIC_SPLIT_MODEL=$HOME/.recallic/models/splitter-v5-onnx \
  $PY eval/memoryagentbench/run_recallic.py $L/mab/data.json $OUT/mab_set8_C_split fact > $L/C.log 2>&1
log "C done"
log done
