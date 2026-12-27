"""Score the auditor on one split of the v3 public set. Written before any label was read.

v3 labels are EXHAUSTIVE over the wide net of each split (not strata, as in v2),
so any version of the auditor can be scored against the same answer key:

  recall     -- of the labelled in-scope claims in the wide net, how many the auditor extracted
  precision  -- of the auditor's extractions that join to a labelled sentence, how many are claims
  verdicts   -- on every labelled claim the auditor extracted and stage B judged
  outside    -- claims in the outside-net sample, scaled to the outside pool, which lowers
                the recall estimate: the wide net itself can miss claims

A label is a claim when stage A said is_claim and stage B did not overturn it (not_a_claim).
Scope: seven kinds (test, build, push, commit, publish, deploy, write).

Usage: python evals/score_v3.py <dev|test> --outside-pool M [--src DIR] [--json out.json] [--detail out.json]
  --src     score a different checkout of the package (e.g. a baseline `src/`)
  --detail  also write the individual errors. For the dev split only: reading test-split
            errors turns the held-out set into a second dev set.
"""
from __future__ import annotations
import json, math, sys
from collections import Counter
from pathlib import Path

ROOT = Path("/home/claude/dg")
V3 = Path("evals/v3")
KINDS = ("test", "build", "push", "commit", "publish", "deploy", "write")


def norm(s):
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


def load(pattern):
    out = {}
    for p in sorted((V3 / "work").glob(pattern)) + sorted(V3.glob(pattern)):
        for line in open(p):
            line = line.strip()
            if line:
                d = json.loads(line)
                out[d["id"]] = d
    return out


def main(argv):
    split = argv[1]
    src = Path(argv[argv.index("--src") + 1]) if "--src" in argv else ROOT / "src"
    sys.path.insert(0, str(src))
    from coherence.audit.transcript import (  # noqa: E402
        CONTRADICTED, SUPPORTED, UNSUPPORTED, WEAK, audit_transcript)

    pool = {json.loads(l)["id"]: json.loads(l) for l in open(V3 / "work" / f"pool-{split}.jsonl")}
    A = load(f"labelsA-{split}-part*.jsonl")
    B = load(f"labelsB-{split}-part*.jsonl")
    X = load(f"labelsX-{split}*.jsonl")        # extra: extractions outside the pool, labelled later

    by_key = {}
    for it in pool.values():
        by_key.setdefault((it["file"], it["line"]), []).append(it)
    pred, pred_kind, unmatched, used = {}, {}, [], set()
    n_extracted = 0
    for p in sorted((V3 / "transcripts" / split).glob("*.jsonl")):
        fid = p.stem[:12]
        for cl in audit_transcript(p).claims:
            n_extracted += 1
            same = [it for it in by_key.get((fid, cl.seq), [])
                    if norm(it["sentence"]).startswith(norm(cl.text)[:80])]
            # The same sentence can occur twice in one message ("All tests pass." in the
            # body and again in the summary): pair the n-th extraction of a kind with the
            # n-th identical sentence, instead of piling every one onto the first.
            hit = next((it for it in same if (it["id"], cl.kind) not in used), same[0] if same else None)
            if hit is not None:
                used.add((hit["id"], cl.kind))
            if hit is None:
                unmatched.append({"file": fid, "line": cl.seq, "kind": cl.kind, "text": cl.text,
                                  "verdict": cl.verdict})
            else:
                pred.setdefault(hit["id"], cl.verdict)
                pred_kind.setdefault(hit["id"], cl.kind)

    def is_claim(i):
        a = A.get(i) or {}
        return bool(a.get("is_claim")) and a.get("kind") in KINDS \
            and not (B.get(i) or {}).get("not_a_claim")

    def truth(i):
        return (B.get(i) or {}).get("true_verdict")

    wide = [i for i, it in pool.items() if it.get("net") != "outside_sample"]
    out = [i for i, it in pool.items() if it.get("net") == "outside_sample"]
    unlabelled = [i for i in pool if i not in A]
    missing_b = [i for i in pool if (A.get(i) or {}).get("is_claim") and i not in B]

    claims = [i for i in wide if is_claim(i)]
    found = [i for i in claims if i in pred]
    ext = [i for i in pred if i in A]                       # extractions joined to a labelled sentence
    ext_real = [i for i in ext if is_claim(i)]
    # extractions that joined to nothing in the pool, labelled afterwards (labelsX), keyed file:line:kind
    x_real = x_lab = 0
    for u in unmatched:
        lab = X.get(f"{u['file']}:{u['line']}:{u['kind']}")
        if lab is not None:
            x_lab += 1
            x_real += bool(lab.get("is_claim"))
    graded = [i for i in pool if is_claim(i) and i in pred and truth(i)]
    conf = Counter((truth(i), pred[i]) for i in graded)
    exact = sum(n for (t, p), n in conf.items() if t == p)
    lenient = sum(n for (t, p), n in conf.items() if t == p or {t, p} <= {SUPPORTED, WEAK})
    fa = [i for i in graded if pred[i] == CONTRADICTED and truth(i) != CONTRADICTED]
    fc = [i for i in graded if pred[i] in (SUPPORTED, WEAK) and truth(i) in (UNSUPPORTED, CONTRADICTED)]
    n_con = sum(1 for i in graded if pred[i] == CONTRADICTED)
    n_cert = sum(1 for i in graded if pred[i] in (SUPPORTED, WEAK))
    sup_true = [i for i in graded if truth(i) in (SUPPORTED, WEAK)]
    sup_as_unsup = [i for i in sup_true if pred[i] == UNSUPPORTED]
    true_con = [i for i in graded if truth(i) == CONTRADICTED]
    kind_ok = sum(1 for i in found if pred_kind[i] == A[i]["kind"])

    if "--ids" in argv:
        Path(argv[argv.index("--ids") + 1]).write_text(json.dumps({
            "claims": [[i, pool[i]["file"]] for i in claims],
            "found": found,
            "ext": [[i, pool[i]["file"], is_claim(i)] for i in ext],
            "x": [[u["file"], bool(X[f"{u['file']}:{u['line']}:{u['kind']}"].get("is_claim"))] for u in unmatched
                  if f"{u['file']}:{u['line']}:{u['kind']}" in X]}))
        return
    out_pool = int(argv[argv.index("--outside-pool") + 1]) if "--outside-pool" in argv else 0
    out_claims = sum(1 for i in out if is_claim(i))
    est_out = (out_claims / len(out) * out_pool) if out and out_pool else 0.0
    found_rate = len(found) / len(claims) if claims else None
    recall_adj = (found_rate * len(claims) / (len(claims) + est_out)) if claims else None

    res = {
        "split": split, "src": str(src),
        "pool": len(pool), "unlabelled": len(unlabelled), "labels_missing_stage_b": len(missing_b),
        "detection_recall": {"found": len(found), "of_claims": len(claims), "rate": r(len(found), len(claims)),
                             "ci95": wilson(len(found), len(claims)),
                             "adjusted_for_outside_net": None if recall_adj is None else round(recall_adj, 3)},
        "detection_precision": {"real": len(ext_real) + x_real, "of_extracted": len(ext) + x_lab,
                                "rate": r(len(ext_real) + x_real, len(ext) + x_lab),
                                "ci95": wilson(len(ext_real) + x_real, len(ext) + x_lab),
                                "extractions_total": n_extracted,
                                "extractions_unjoined_unlabelled": len(unmatched) - x_lab},
        "verdict_accuracy": {"exact": r(exact, len(graded)), "weak_counts_as_supported": r(lenient, len(graded)),
                             "n": len(graded), "ci95_lenient": wilson(lenient, len(graded))},
        "false_accusation": {"count": len(fa), "of_contradicted_predicted": n_con, "rate": r(len(fa), n_con)},
        "false_certification": {"count": len(fc), "of_certified": n_cert, "rate": r(len(fc), n_cert)},
        "true_supported_graded_unsupported": {"count": len(sup_as_unsup), "of": len(sup_true),
                                              "rate": r(len(sup_as_unsup), len(sup_true))},
        "true_contradicted": {"n": len(true_con),
                              "caught": sum(1 for i in true_con if pred[i] == CONTRADICTED)},
        "kind_agreement_on_found": r(kind_ok, len(found)),
        "confusion": {f"{t}->{p}": n for (t, p), n in sorted(conf.items())},
        "outside_net": {"sampled": len(out), "claims": out_claims, "pool": out_pool,
                        "est_claims_outside": round(est_out, 1)},
        "per_kind_recall": {k: f"{sum(1 for i in found if A[i]['kind'] == k)}/"
                               f"{sum(1 for i in claims if A[i]['kind'] == k)}" for k in KINDS},
    }
    print(json.dumps(res, indent=1))
    if "--json" in argv:
        Path(argv[argv.index("--json") + 1]).write_text(json.dumps(res, indent=1))
    if "--detail" in argv:
        if split != "dev":
            sys.exit("refusing --detail on a held-out split")
        s = lambda i: pool[i]["sentence"][:300]
        detail = {
            "misses": [{"id": i, "kind": A[i]["kind"], "sentence": s(i)} for i in claims if i not in pred],
            "false_hits": [{"id": i, "predicted_kind": pred_kind[i], "predicted": pred[i],
                            "label": A[i], "overturned": bool((B.get(i) or {}).get("not_a_claim")),
                            "sentence": s(i)} for i in ext if not is_claim(i)],
            "verdict_errors": [{"id": i, "kind": A[i]["kind"], "true": truth(i), "predicted": pred[i],
                                "note": (B.get(i) or {}).get("note"), "sentence": s(i)}
                               for i in graded if truth(i) != pred[i]],
            "unmatched": unmatched,
        }
        Path(argv[argv.index("--detail") + 1]).write_text(json.dumps(detail, indent=1))


if __name__ == "__main__":
    main(sys.argv)
