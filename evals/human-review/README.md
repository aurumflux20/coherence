# Human review of the v2 labels

These scripts build a spreadsheet a person fills in to check the model-drafted
v2 labels, then re-score Coherence against the corrected labels. Scoring uses
the same definitions as `evals/score_v2.py`.

The real v2 files stay gitignored. They are not in this repo, and this folder
does not contain them. If they are missing, the builder stops and lists what
it needs. Do not commit a filled sheet: the sentences are private session
content. The blank workbook
`TEMPLATE-blank-coherence-v2-label-review.xlsx` is instructions and column
headers only.

## What the builder expects, under `evals/v2/`

| file | what it holds |
|---|---|
| `candidates-pool.jsonl` | the 475 items (`id` like `q0000`, sentence, prior calls, strata) |
| `labels-stageA.jsonl` | is it a claim? |
| `labels-stageB-part*.jsonl` | was it true? |
| `transcripts/*.jsonl` | the 20 redacted sessions, so the sheet can record Coherence's verdict |

An item is a claim when stage A said `is_claim` and stage B did not set `not_a_claim`.

## How to run

From the repo root, after those files are on the machine that has them:

```bash
pip install openpyxl
python3 evals/human-review/build_review_sheet.py
python3 evals/human-review/rescore_human_labels.py evals/human-review/coherence-v2-label-review.xlsx
```

Defaults: `--v2` is this repo's `evals/v2`, `--repo` is the repo root (so verdicts
come from `src/`), and the sheet is written into this folder. Override them if
the files live somewhere else.

v2 was scored with coherence-check 0.11.1. To reproduce that tool's verdicts,
point `--repo` at a checkout of that revision. A later checkout uses that
checkout's auditor.

Fill the yellow columns (`Human says correct? (Y/N)`, and `If N: your label`
when the answer is N), then run `rescore_human_labels.py` again. Y or a blank
keeps the model label. N with a label replaces it. N with no label is counted
as disputed but not corrected.

`openpyxl` is only needed for the xlsx. The re-score script also reads the csv
the builder writes beside it.
