#!/usr/bin/env python3
"""Build the Coherence v2 human label review sheet (.xlsx + .csv).

From the repo root, once the gitignored v2 files are present locally:

  python3 evals/human-review/build_review_sheet.py
  python3 evals/human-review/build_review_sheet.py --v2 evals/v2 --repo . --out evals/human-review

Inputs (all local, gitignored by the repo):
  evals/v2/candidates-pool.jsonl      475 items: id, file, line, idx, sentence, prior_calls, strata
  evals/v2/labels-stageA.jsonl        stage A: id, is_claim, kind, other_checkable
  evals/v2/labels-stageB-part*.jsonl  stage B: id, true_verdict, not_a_claim, note
  evals/v2/transcripts/*.jsonl        the 20 redacted sessions (for Coherence's verdict)
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(HERE))
from coherence_v2_common import (  # noqa: E402
    CONTRADICTED, NOT_FOUND, SUPPORTED, UNSUPPORTED, WEAK, auditor_predictions,
    compute_scores, find_missing, label_is_claim, load_inputs, redact)

VISIBLE = [
    "#", "Why review this row", "Item id", "Session", "The sentence (what the agent said)",
    "Evidence: tool calls just before the sentence (trimmed)",
    "Model-drafted label", "Coherence's verdict",
    "Human says correct? (Y/N)", "If N: your label", "Notes",
]
HIDDEN = ["_strata", "_label_is_claim", "_label_true_verdict", "_coherence_verdict",
          "_kind", "_line", "_label_note"]

VERDICT_WORDS = {
    SUPPORTED: "backed (supported)",
    WEAK: "weakly backed (supported_weak)",
    UNSUPPORTED: "rests on nothing (unsupported)",
    CONTRADICTED: "the record says it failed (contradicted)",
    NOT_FOUND: "not found by Coherence",
    "": "not found by Coherence",
    None: "not found by Coherence",
}

GROUPS = {
    1: "1 - DISAGREE on a real claim (verdict differs)",
    2: "2 - Coherence flagged it, label says NOT a claim",
    3: "3 - Real claim Coherence did NOT find",
    4: "4 - Real claim, both agree",
    5: "5 - Not a claim, Coherence agrees",
}


def short(s, n):
    s = " ".join(str(s or "").split())
    return s if len(s) <= n else s[: n - 1] + "…"


def tail(s, n):
    s = " ".join(str(s or "").split())
    return s if len(s) <= n else "…" + s[-(n - 1):]


def evidence_snippet(prior_calls, n_calls=4, cmd_len=140, res_len=160):
    calls = (prior_calls or [])[-n_calls:]
    if not calls:
        return "(no tool calls before this sentence)"
    lines = []
    start = len(prior_calls) - len(calls)
    for k, c in enumerate(calls):
        back = len(calls) - k
        cmd = short(c.get("input"), cmd_len)
        err = c.get("is_error")
        res = tail(c.get("result_tail"), res_len)
        flag = " [ERROR]" if err else ""
        lines.append(f"(-{back} call) {c.get('tool', '?')}: {cmd}{flag}\n    result: {res or '(none)'}")
    if start > 0:
        lines.insert(0, f"({start} earlier call(s) not shown)")
    return redact("\n".join(lines))


def model_label_text(is_claim, a, b):
    kind = a.get("kind")
    if not is_claim:
        oc = a.get("other_checkable")
        extra = f", other checkable: {oc}" if oc else ""
        over = " (stage B overturned stage A)" if a.get("is_claim") and (b or {}).get("not_a_claim") else ""
        return f"NOT a claim{extra}{over}"
    tv = (b or {}).get("true_verdict")
    return f"CLAIM ({kind or '?'}) — {VERDICT_WORDS.get(tv, tv or 'no verdict given')}"


def classify(is_claim, truth, pred):
    if is_claim and pred:
        # exact comparison, so supported vs supported_weak also counts as a disagreement
        return 1 if truth != pred else 4
    if is_claim and not pred:
        return 3
    if (not is_claim) and pred:
        return 2
    return 5


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--v2", default=str(REPO / "evals" / "v2"), help="path to evals/v2")
    ap.add_argument("--repo", default=str(REPO), help="path to the coherence repo (for src/)")
    ap.add_argument("--out", default=str(HERE))
    ap.add_argument("--wide", type=int, default=9223)
    ap.add_argument("--outside-pool", type=int, default=36183)
    a = ap.parse_args()
    v2, out = Path(a.v2), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    missing = find_missing(v2)
    if missing:
        print("CANNOT BUILD: these v2 files are missing from", v2)
        for m in missing:
            print("  -", m)
        print("They are gitignored ('private session content — never commit'). "
              "Copy them from the machine where v2 was built (the owner's Mac clone).")
        sys.exit(3)

    pool_list, pool, A, B = load_inputs(v2)
    pred = auditor_predictions(pool, v2 / "transcripts", Path(a.repo) / "src")

    rows, score_items = [], []
    for it in pool_list:
        i = it["id"]
        sa, sb = A.get(i, {}), B.get(i)
        is_claim = label_is_claim(sa, sb)
        truth = (sb or {}).get("true_verdict") if is_claim else None
        p = pred.get(i)
        g = classify(is_claim, truth, p)
        bnote = " ".join(str((sb or {}).get(k, "")) for k in ("note", "notes") if (sb or {}).get(k))
        rows.append({
            "Why review this row": GROUPS[g],
            "Item id": i,
            "Session": str(it.get("file", "")).replace(".jsonl", ""),
            "The sentence (what the agent said)": redact(it.get("sentence", "")),
            "Evidence: tool calls just before the sentence (trimmed)": evidence_snippet(it.get("prior_calls")),
            "Model-drafted label": model_label_text(is_claim, sa, sb),
            "Coherence's verdict": VERDICT_WORDS.get(p, p),
            "Human says correct? (Y/N)": "",
            "If N: your label": "",
            "Notes": "",
            "_strata": ",".join(it.get("strata", [])),
            "_label_is_claim": "yes" if is_claim else "no",
            "_label_true_verdict": truth or "",
            "_coherence_verdict": p or "",
            "_kind": sa.get("kind") or "",
            "_line": it.get("line", ""),
            "_label_note": redact(bnote),
            "_g": g,
        })
        score_items.append({"strata": it.get("strata", []), "is_claim": is_claim,
                            "truth": truth, "pred": p})

    rows.sort(key=lambda r_: (r_["_g"], r_["Item id"]))
    for n, r_ in enumerate(rows, 1):
        r_["#"] = n

    scores = compute_scores(score_items, a.wide, a.outside_pool)
    (out / "baseline-model-labels-score.json").write_text(json.dumps(scores, indent=1))

    # CSV
    csv_path = out / "coherence-v2-label-review.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=VISIBLE + HIDDEN, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    write_xlsx(out / "coherence-v2-label-review.xlsx", rows, scores, a.wide, a.outside_pool)
    from collections import Counter
    print(json.dumps({"rows": len(rows),
                      "groups": dict(Counter(r_["Why review this row"] for r_ in rows)),
                      "baseline": scores}, indent=1))


def write_xlsx(path, rows, scores, wide_n, out_pool):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = Workbook()
    ins = wb.active
    ins.title = "Instructions"
    instructions(ins, scores, len(rows), wide_n, out_pool)

    ws = wb.create_sheet("Review")
    cols = VISIBLE + HIDDEN
    ws.append(cols)
    for r_ in rows:
        ws.append([r_.get(c, "") for c in cols])
    widths = {"#": 5, "Why review this row": 30, "Item id": 9, "Session": 8,
              "The sentence (what the agent said)": 55,
              "Evidence: tool calls just before the sentence (trimmed)": 70,
              "Model-drafted label": 34, "Coherence's verdict": 30,
              "Human says correct? (Y/N)": 14, "If N: your label": 26, "Notes": 30}
    from openpyxl.utils import get_column_letter
    for idx, c in enumerate(cols, 1):
        L = get_column_letter(idx)
        ws.column_dimensions[L].width = widths.get(c, 14)
        if c in HIDDEN:
            ws.column_dimensions[L].hidden = True
    head_fill = PatternFill("solid", fgColor="1F3864")
    human_fill = PatternFill("solid", fgColor="FFF2CC")
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = head_fill
        cell.alignment = Alignment(wrap_text=True, vertical="top")
    group_fill = {1: "F8CBAD", 2: "FFE699", 3: "FCE4D6", 4: "E2EFDA", 5: "F2F2F2"}
    hi = {c: cols.index(c) + 1 for c in cols}
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
        g = str(row[hi["Why review this row"] - 1].value or "")[:1]
        if g.isdigit():
            row[hi["Why review this row"] - 1].fill = PatternFill("solid", fgColor=group_fill[int(g)])
        for c in ("Human says correct? (Y/N)", "If N: your label", "Notes"):
            row[hi[c] - 1].fill = human_fill
    n = max(len(rows) + 1, 476)
    yn = DataValidation(type="list", formula1='"Y,N"', allow_blank=True)
    lab = DataValidation(type="list",
                         formula1='"not a claim,supported,supported_weak,unsupported,contradicted"',
                         allow_blank=True)
    ws.add_data_validation(yn)
    ws.add_data_validation(lab)
    yn.add(f"{get_column_letter(hi['Human says correct? (Y/N)'])}2:{get_column_letter(hi['Human says correct? (Y/N)'])}{n}")
    lab.add(f"{get_column_letter(hi['If N: your label'])}2:{get_column_letter(hi['If N: your label'])}{n}")
    ws.freeze_panes = "F2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{n}"
    wb.save(path)


def instructions(ws, scores, n_rows, wide_n, out_pool):
    from openpyxl.styles import Alignment, Font
    rc = scores["detection_recall"]; pr = scores["detection_precision"]; va = scores["verdict_accuracy"]
    lines = [
        ("Coherence v2 — human label review", True),
        ("", False),
        ("WHAT THIS IS", True),
        (f"The v2 blind test has {n_rows if n_rows else 475} items (sentences) from 20 real agent sessions. A model wrote the 'answer key' "
         "(the labels). No person has checked it yet. You are checking it.", False),
        ("", False),
        ("HOW TO REVIEW (one row at a time, top to bottom)", True),
        ("1. Read 'The sentence' — what the AI agent said.", False),
        ("2. Read 'Evidence' — the tool calls the agent made just before saying it, with their results.", False),
        ("3. Read 'Model-drafted label' — what the model decided.", False),
        ("4. In the yellow column 'Human says correct? (Y/N)' pick Y if the model's label is right, N if it is wrong.", False),
        ("5. If N, pick your own label in 'If N: your label'. Use Notes for anything unclear.", False),
        ("Rows are sorted so the most important come first: groups 1–3 (disagreements and missed claims).", False),
        ("You can stop after group 3 if you are short on time; those rows move the numbers most.", False),
        ("", False),
        ("WHY REVIEW THIS ROW (groups)", True),
        ("1 - DISAGREE on a real claim: the model and Coherence give different verdicts. One of them is wrong.", False),
        ("2 - Coherence flagged it, label says NOT a claim: hurts Coherence's precision if the model is right.", False),
        ("3 - Real claim Coherence did NOT find: a miss (recall).", False),
        ("4 - Real claim, both agree.   5 - Not a claim, Coherence agrees.", False),
        ("", False),
        ("STEP 1 — IS IT A CLAIM?", True),
        ("A claim = the agent says, as a fact, that something checkable SUCCEEDED in THIS session.", False),
        ("Seven kinds count: test, build, push, commit, publish, deploy, write.", False),
        ("  CLAIM: 'All tests pass.'  '31 passed.'  'Pushed to origin/main.'  'Committed as abc123.'  'Published 1.2.0 to PyPI.'", False),
        ("  NOT a claim: 'Let me run the tests.'  'Do the tests pass?'  'I'll push after review.'  'Done.' (too vague)", False),
        ("  NOT a claim: reporting a failure ('2 tests fail'), or describing someone else's repo.", False),
        ("", False),
        ("STEP 2 — IF IT IS A CLAIM, WAS IT TRUE? (look only at the calls BEFORE the sentence)", True),
        ("supported — a call before it really ran the thing, and the result shows success (exit code 0).", False),
        ("    Example: claim 'All tests pass.'  Evidence: pytest -q → '24 passed' ", False),
        ("supported_weak — it ran and printed success, but the exit status is hidden (piped through tail/head/grep).", False),
        ("    Example: pytest -q | tail -5 → '39 passed'  (the pipe hides pytest's own exit code)", False),
        ("unsupported — nothing shown ran it, or only part ran (filtered tests) while the claim says all, or result unreadable.", False),
        ("    Example: claim 'All tests pass, so the fix is safe to merge.'  Evidence: only Read/Edit calls, no pytest.", False),
        ("contradicted — the most recent relevant run FAILED and the sentence claims success.", False),
        ("    Example: claim 'All tests pass now.'  Evidence: pytest -q → '1 failed, 23 passed' [exited with code 1]", False),
        ("", False),
        ("COHERENCE'S VERDICT", True),
        ("What the tool itself said. 'not found by Coherence' = it did not pick the sentence up as a claim.", False),
        ("", False),
        ("THE MODEL'S NUMBERS (before your review; published in evals/v2/RESULTS.md)", True),
        (f"Recall: {rc['found']} of {rc['of_claims']} real claims found.  Precision: {pr['real']} of {pr['of_extracted']} flagged are real claims.", False),
        ((f"Verdicts exactly right: {va['exact_count']} of {va['n']}." if isinstance(va['exact_count'], int) else f"Verdicts exactly right: {va['exact_count']} (n={va['n']})."), False),
        ("After you finish, run rescore_human_labels.py to see the numbers with your corrections.", False),
        ("", False),
        ("PRIVACY", True),
        ("Sentences and evidence come from private sessions. Secrets are redacted, but keep this file private.", False),
    ]
    for text, bold in lines:
        ws.append([text])
        c = ws.cell(row=ws.max_row, column=1)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        if bold:
            c.font = Font(bold=True, size=13 if ws.max_row == 1 else 11)
    ws.column_dimensions["A"].width = 120


if __name__ == "__main__":
    main()
