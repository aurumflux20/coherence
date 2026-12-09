"""Build the v3 labelling pool for one split: EVERY wide-net candidate plus the
outside-net sample, shuffled, ids assigned. Exhaustive (not strata) so that any
version of the auditor can be scored against the same labels.

Writes, under evals/v3/work/ (gitignored -- it carries session text):
  pool-<split>.jsonl               full items (file, line, idx, sentence, prior_calls, net, id)
  stageA-<split>-partNN.jsonl      what a stage-A labeller sees: id + sentence
Usage: python3 evals/make_pool_v3.py <dev|test> [items_per_part]
"""
from __future__ import annotations
import json, random, sys
from pathlib import Path

W = Path("evals/v3/work")
SEED = 20261209


def main(split: str, per_part: int = 520):
    items = [json.loads(l) for l in open(W / f"candidates-{split}.jsonl")]
    random.Random(f"{SEED}-{split}").shuffle(items)
    for i, it in enumerate(items):
        it["id"] = f"{split[0]}{i:04d}"
    with open(W / f"pool-{split}.jsonl", "w") as f:
        for it in items:
            f.write(json.dumps(it) + "\n")
    parts = [items[i:i + per_part] for i in range(0, len(items), per_part)]
    for n, part in enumerate(parts):
        with open(W / f"stageA-{split}-part{n:02d}.jsonl", "w") as f:
            for it in part:
                f.write(json.dumps({"id": it["id"], "sentence": it["sentence"]}) + "\n")
    print(json.dumps({"split": split, "items": len(items), "parts": len(parts)}))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 520)
