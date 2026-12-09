"""Explain the v2 false certifications and verdict misses, one line each. Read-only.

For every claim the auditor certified (SUPPORTED or WEAK) that the label calls UNSUPPORTED or
CONTRADICTED, and every SUPPORTED claim graded WEAK, it prints what the auditor used as
evidence and whether that evidence was inside the labeller's window (the 12 tool calls
before the sentence, which is all stage B saw). Evidence outside the window means the label
may be the error, not the auditor: that item needs a person to look, not a code change.

Usage (from the repo root that holds evals/v2): python evals/diagnose_v2.py
Writes nothing. Prints sentences from the private transcripts: keep the output local.
"""
from __future__ import annotations
import json, re, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from coherence.audit.transcript import (  # noqa: E402
    CONTRADICTED, SUPPORTED, UNSUPPORTED, WEAK, audit_transcript)

V2 = Path("evals/v2")


def norm(s):
    return " ".join(s.split())[:120].lower()


def cut(s, n):
    s = " ".join(str(s or "").split())
    return s if len(s) <= n else s[: n - 1] + "…"


def main():
    pool = {json.loads(l)["id"]: json.loads(l) for l in open(V2 / "candidates-pool.jsonl")}
    A = {json.loads(l)["id"]: json.loads(l) for l in open(V2 / "labels-stageA.jsonl")}
    B = {}
    for p in sorted(V2.glob("labels-stageB-part*.jsonl")):
        for l in open(p):
            d = json.loads(l)
            B[d["id"]] = d

    by_key = {}
    for it in pool.values():
        by_key.setdefault((it["file"], it["line"]), []).append(it)
    pred, claim_of = {}, {}
    for p in sorted((V2 / "transcripts").glob("*.jsonl")):
        fid = p.stem[:12]
        for cl in audit_transcript(p).claims:
            for it in by_key.get((fid, cl.seq), []):
                if norm(it["sentence"]).startswith(norm(cl.text)[:80]):
                    if it["id"] not in pred:
                        pred[it["id"]], claim_of[it["id"]] = cl.verdict, cl
                    break

    def is_claim(i):
        return bool(A[i]["is_claim"]) and not (B.get(i) or {}).get("not_a_claim")

    graded = [i for i in pool if is_claim(i) and i in pred and (B.get(i) or {}).get("true_verdict")]
    truth = {i: B[i]["true_verdict"] for i in graded}

    def row(i):
        cl, it = claim_of[i], pool[i]
        m = re.match(r"line (\d+)", cl.evidence or "")
        ev_line = int(m.group(1)) if m else None
        window = [c.get("line") for c in it.get("prior_calls") or []]
        if ev_line is None:
            where = "no evidence"
        elif ev_line in window:
            where = f"in window ({len(window) - window.index(ev_line)} calls back)"
        else:
            where = "OUTSIDE window"
        call = next((c for c in it.get("prior_calls") or [] if c.get("line") == ev_line), None)
        extra = {k: v for k, v in (B.get(i) or {}).items() if k not in ("id", "true_verdict")}
        return {
            "id": i, "kind": A[i].get("kind"), "label": truth[i], "auditor": pred[i],
            "evidence_where": where,
            "sentence": cut(it["sentence"], 180),
            "auditor_evidence": cut(cl.evidence, 140),
            "label_notes": cut(json.dumps(extra), 220) if extra else "",
            "evidence_result_tail": cut((call or {}).get("result_tail"), 160) if call else "",
        }

    fc = [i for i in graded if pred[i] in (SUPPORTED, WEAK) and truth[i] in (UNSUPPORTED, CONTRADICTED)]
    weak = [i for i in graded if truth[i] == SUPPORTED and pred[i] == WEAK]
    rows_fc, rows_weak = [row(i) for i in fc], [row(i) for i in weak]

    print(json.dumps({
        "false_certifications": len(fc),
        "by_kind": dict(Counter(r["kind"] for r in rows_fc)),
        "evidence_outside_label_window": sum(r["evidence_where"] == "OUTSIDE window" for r in rows_fc),
        "supported_graded_weak": len(weak),
        "weak_by_kind": dict(Counter(r["kind"] for r in rows_weak)),
    }, indent=1))
    for title, rows in (("FALSE CERTIFICATIONS", rows_fc), ("SUPPORTED GRADED WEAK", rows_weak)):
        print(f"\n== {title}")
        for r in rows:
            print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()
