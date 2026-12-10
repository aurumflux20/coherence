#!/usr/bin/env python3
"""Re-score Coherence on the v2 set using the HUMAN-corrected labels from the review sheet.

  python3 evals/human-review/rescore_human_labels.py evals/human-review/coherence-v2-label-review.xlsx

How a row's final label is chosen:
  'Human says correct? (Y/N)' = Y, or blank  -> keep the model-drafted label
  = N and 'If N: your label' filled         -> use the human's label
  = N and 'If N: your label' blank          -> keep the model label, counted as "disputed, not corrected"

Allowed values for 'If N: your label':
  not a claim | supported | supported_weak | unsupported | contradicted

Coherence's verdict for each row comes from the hidden '_coherence_verdict' column written by
build_review_sheet.py. Strata come from the hidden '_strata' column.
Prints the model-label scores and the human-corrected scores side by side, using the same
definitions as the repo's evals/score_v2.py.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from coherence_v2_common import compute_scores  # noqa: E402

VERDICTS = {"supported", "supported_weak", "unsupported", "contradicted"}


def load_rows(path: Path):
    if path.suffix.lower() == ".csv":
        with open(path, newline="", encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))
    from openpyxl import load_workbook
    wb = load_workbook(path, data_only=True)
    ws = wb["Review"] if "Review" in wb.sheetnames else wb.active
    it = ws.iter_rows(values_only=True)
    header = [str(h) if h is not None else "" for h in next(it)]
    rows = []
    for vals in it:
        if all(v is None for v in vals):
            continue
        rows.append({h: ("" if v is None else v) for h, v in zip(header, vals)})
    return rows


def clean(v):
    return str(v or "").strip().lower()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet")
    ap.add_argument("--wide", type=int, default=9223)
    ap.add_argument("--outside-pool", type=int, default=36183)
    ap.add_argument("--json", help="write results to this file")
    a = ap.parse_args()
    rows = load_rows(Path(a.sheet))

    need = ["Item id", "_strata", "_label_is_claim", "_label_true_verdict", "_coherence_verdict",
            "Human says correct? (Y/N)", "If N: your label"]
    missing = [c for c in need if rows and c not in rows[0]]
    if not rows or missing:
        sys.exit(f"Sheet is empty or missing columns: {missing}")

    model_items, human_items = [], []
    stats = {"rows": len(rows), "reviewed_Y": 0, "reviewed_N": 0, "blank": 0,
             "corrected": 0, "disputed_not_corrected": 0, "bad_values": []}
    for r_ in rows:
        strata = [s for s in str(r_["_strata"]).split(",") if s]
        m_claim = clean(r_["_label_is_claim"]) == "yes"
        m_truth = clean(r_["_label_true_verdict"]) or None
        pred = clean(r_["_coherence_verdict"]) or None
        yn = clean(r_["Human says correct? (Y/N)"]).upper()
        corr = clean(r_["If N: your label"]).replace(" ", "_")
        h_claim, h_truth = m_claim, m_truth
        if yn == "Y":
            stats["reviewed_Y"] += 1
        elif yn == "N":
            stats["reviewed_N"] += 1
            if corr in ("not_a_claim", "not", "no"):
                h_claim, h_truth = False, None
                stats["corrected"] += 1
            elif corr in VERDICTS:
                h_claim, h_truth = True, corr
                stats["corrected"] += 1
            elif corr == "":
                stats["disputed_not_corrected"] += 1
            else:
                stats["bad_values"].append({"id": r_["Item id"], "value": r_["If N: your label"]})
        else:
            stats["blank"] += 1
        model_items.append({"strata": strata, "is_claim": m_claim, "truth": m_truth, "pred": pred})
        human_items.append({"strata": strata, "is_claim": h_claim, "truth": h_truth, "pred": pred})

    res = {
        "review_progress": stats,
        "model_labels": compute_scores(model_items, a.wide, a.outside_pool),
        "human_corrected_labels": compute_scores(human_items, a.wide, a.outside_pool),
    }
    print(json.dumps(res, indent=1))
    if a.json:
        Path(a.json).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
