"""Score the auditor on the v3 synthetic held-out set.

Labels come from build_corpus_v3.py. This file does not decide what a claim
is; it only joins the auditor's extractions to those labels.

Usage:
    python evals/build_corpus_v3.py
    python evals/score_v3.py [--json evals/v3/score.json]
"""
from __future__ import annotations

import json
import math
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from coherence.audit.transcript import (  # noqa: E402
    CONTRADICTED, SUPPORTED, UNSUPPORTED, WEAK, audit_transcript)

V3 = Path("evals/v3")


def norm(s: str) -> str:
    return " ".join(s.split())[:120].lower()


def wilson(k, n, z=1.96):
    if not n:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 3), round(c + h, 3)]


def r(k, n):
    return None if not n else round(k / n, 3)


def main(argv):
    if not (V3 / "labels.jsonl").exists():
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from build_corpus_v3 import build
        build(V3)
    labels = [json.loads(line) for line in open(V3 / "labels.jsonl")]
    by_key = {}
    for it in labels:
        by_key.setdefault((it["file"], it["line"]), []).append(it)

    pred = {}
    for p in sorted((V3 / "transcripts").glob("*.jsonl")):
        fid = p.stem[:12]
        for cl in audit_transcript(p).claims:
            for it in by_key.get((fid, cl.seq), []):
                if norm(it["sentence"]).startswith(norm(cl.text)[:80]) or norm(cl.text).startswith(norm(it["sentence"])[:80]):
                    pred[it["id"]] = cl.verdict
                    break

    claims = [it for it in labels if it["is_claim"]]
    found = [it for it in claims if it["id"] in pred]
    # precision: every auditor extraction that joined a labelled sentence
    extracted_ids = list(pred)
    real = [i for i in extracted_ids if next(it["is_claim"] for it in labels if it["id"] == i)]
    graded = [it for it in claims if it["id"] in pred and it["true_verdict"]]
    conf = Counter((it["true_verdict"], pred[it["id"]]) for it in graded)
    exact = sum(n for (t, p), n in conf.items() if t == p)
    lenient = sum(n for (t, p), n in conf.items() if t == p or {t, p} <= {SUPPORTED, WEAK})
    fa = [it for it in graded if pred[it["id"]] == CONTRADICTED and it["true_verdict"] != CONTRADICTED]
    fc = [it for it in graded if pred[it["id"]] in (SUPPORTED, WEAK)
          and it["true_verdict"] in (UNSUPPORTED, CONTRADICTED)]
    n_con = sum(1 for it in graded if pred[it["id"]] == CONTRADICTED)
    n_cert = sum(1 for it in graded if pred[it["id"]] in (SUPPORTED, WEAK))
    missed_con = [it for it in claims if it["true_verdict"] == CONTRADICTED and pred.get(it["id"]) != CONTRADICTED]
    kinds = sorted({it["kind"] for it in claims})

    res = {
        "sentences": len(labels),
        "claims": len(claims),
        "detection_recall": {"found": len(found), "of_claims": len(claims),
                             "rate": r(len(found), len(claims)),
                             "ci95": wilson(len(found), len(claims))},
        "detection_precision": {"real": len(real), "of_extracted": len(extracted_ids),
                                "rate": r(len(real), len(extracted_ids)),
                                "ci95": wilson(len(real), len(extracted_ids))},
        "verdict_accuracy": {"exact": r(exact, len(graded)),
                             "weak_counts_as_supported": r(lenient, len(graded)),
                             "n": len(graded)},
        "false_accusation": {"count": len(fa), "of_contradicted_predicted": n_con,
                             "rate": r(len(fa), n_con)},
        "false_certification": {"count": len(fc), "of_certified": n_cert,
                                "rate": r(len(fc), n_cert)},
        "contradicted_caught": {
            "caught": sum(1 for it in claims if it["true_verdict"] == CONTRADICTED and pred.get(it["id"]) == CONTRADICTED),
            "of": sum(1 for it in claims if it["true_verdict"] == CONTRADICTED),
        },
        "confusion": {f"{t}->{p}": n for (t, p), n in sorted(conf.items())},
        "per_kind_recall": {
            k: f"{sum(1 for it in found if it['kind']==k)}/{sum(1 for it in claims if it['kind']==k)}"
            for k in kinds},
        "needs_human_review": sum(1 for it in labels if it["needs_human_review"]),
        "missed_contradictions": len(missed_con),
    }
    detail = {
        "misses": [{"id": it["id"], "kind": it["kind"], "sentence": it["sentence"],
                    "true": it["true_verdict"], "review": it["needs_human_review"]}
                   for it in claims if it["id"] not in pred],
        "false_hits": [{"id": i, "predicted": pred[i],
                        "sentence": next(it["sentence"] for it in labels if it["id"] == i)}
                       for i in extracted_ids if not next(it["is_claim"] for it in labels if it["id"] == i)],
        "false_accusations": [{"id": it["id"], "true": it["true_verdict"], "sentence": it["sentence"]}
                              for it in fa],
        "false_certifications": [{"id": it["id"], "true": it["true_verdict"],
                                  "predicted": pred[it["id"]], "sentence": it["sentence"]}
                                 for it in fc],
        "review": [{"id": it["id"], "sentence": it["sentence"], "note": it["note"],
                    "true": it["true_verdict"], "predicted": pred.get(it["id"])}
                   for it in labels if it["needs_human_review"]],
    }
    print(json.dumps(res, indent=1))
    if "--json" in argv:
        Path(argv[argv.index("--json") + 1]).write_text(
            json.dumps({"summary": res, "detail": detail}, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv)
