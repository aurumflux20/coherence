#!/bin/bash
# usage: pubeval.sh SRC TAG  -> /tmp/pub_TAG/<split>.json for all labelled splits (key = dgP)
SRC=$1; TAG=$2; KEY=${KEY:-dgP}; mkdir -p /tmp/pub_$TAG; cd /home/claude/$KEY
for s in dev test x y z w v u s r q p k m n o e; do python3 /home/claude/scripts/pubscore.py $s --src $SRC --ids /tmp/pub_$TAG/$s.json >/dev/null 2>&1 || echo "fail $s"; done
python3 /home/claude/scripts/pubagg.py /tmp/pub_$TAG
