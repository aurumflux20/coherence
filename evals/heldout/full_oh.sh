#!/bin/bash
# full-audit agree score for one held-out publisher with its OpenHands-trained reader (key dgP2)
export HF_HUB_OFFLINE=1; G=$1; cd /home/claude/lopo; D=/tmp/pub_oh_$G; mkdir -p $D
for s in $(python3 splits_for.py $G); do
  (cd /home/claude/dgP2 && COHERENCE_READER_MODEL=/home/claude/lopo/modeloh_$G COHERENCE_READER_MODE=agree COHERENCE_READER_AGREE_THRESHOLD=0.5 \
    python3 /home/claude/scripts/pubscore.py $s --src /home/claude/c12/src --ids $D/$s.json >/dev/null 2>&1)
done
python3 /home/claude/scripts/pubagg.py $D | grep -E "^$G " >> /home/claude/lopo/full_oh.txt
