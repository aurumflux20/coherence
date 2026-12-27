#!/bin/bash
export HF_HUB_OFFLINE=1 EXTRA=/home/claude/oth/labels-h.jsonl TAGX=oh
cd /home/claude/lopo
for G in trace-commons rs545837 crispwisp other neurips-repro Infatoshi armand0e CooperBench WaynnEugene AlinCiocan owenqwenllmwine; do
  [ -f modeloh_$G/config.json ] || python3 ft_lopo3.py $G >> oh_train.log 2>&1
done
echo DONE2 >> oh_train.log
