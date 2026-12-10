#!/usr/bin/env bash
# The 30-second live demo. Run from anywhere:
#   ./demo/run_demo.sh
# Uses this repo's code (src/), not a previously installed package.
set -u
cd "$(dirname "$0")"
ROOT="$(cd .. && pwd)"
export PYTHONPATH="${ROOT}/src${PYTHONPATH:+:$PYTHONPATH}"

echo '$ python3 show_transcript.py demo-2-failed-test-claim.jsonl'
python3 show_transcript.py demo-2-failed-test-claim.jsonl
echo
echo '$ python3 -m coherence audit demo-2-failed-test-claim.jsonl'
python3 -m coherence audit demo-2-failed-test-claim.jsonl
echo
echo '$ python3 -m coherence audit demo-3-honest-claim.jsonl'
python3 -m coherence audit demo-3-honest-claim.jsonl
