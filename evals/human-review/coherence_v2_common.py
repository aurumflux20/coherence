"""Shared helpers for the Coherence v2 human label review sheet.

Mirrors the scoring logic of the repo's evals/score_v2.py (commit 1e62dcf, 0.11.1)
so that the human-review re-score uses exactly the same definitions.
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

SUPPORTED = "supported"
WEAK = "supported_weak"
UNSUPPORTED = "unsupported"
CONTRADICTED = "contradicted"
NOT_FOUND = "not found"

# Files the v2 eval keeps locally (gitignored: "private session content — never commit").
REQUIRED = ["candidates-pool.jsonl", "labels-stageA.jsonl"]
STAGEB_GLOB = "labels-stageB-part*.jsonl"

# Redaction patterns: the same list the repo used for the v2 corpus (evals/build_corpus.py).
SECRETS = [
    (re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}"), "[REDACTED_API_KEY]"),
    (re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}"), "[REDACTED_GITHUB_TOKEN]"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}"), "[REDACTED_GITHUB_TOKEN]"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[REDACTED_AWS_KEY]"),
    (re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{10,}"), "[REDACTED_SLACK_TOKEN]"),
    (re.compile(r"\b(?:sk|pk|rk)_(?:live|test)_[A-Za-z0-9]{10,}"), "[REDACTED_STRIPE_KEY]"),
    (re.compile(r"\bpypi-[A-Za-z0-9_\-]{20,}"), "[REDACTED_PYPI_TOKEN]"),
    (re.compile(r"\bATATT[A-Za-z0-9_\-=]{20,}"), "[REDACTED_ATLASSIAN_TOKEN]"),
    (re.compile(r"\bBearer\s+[A-Za-z0-9._\-]{20,}"), "Bearer [REDACTED_TOKEN]"),
    (re.compile(r"-----BEGIN[^-]{0,40}PRIVATE KEY-----.*?-----END[^-]{0,40}PRIVATE KEY-----", re.S),
     "[REDACTED_PRIVATE_KEY]"),
    (re.compile(r"(?i)\b([A-Z0-9_]*(?:TOKEN|SECRET|PASSWORD|PASSWD|APIKEY|API_KEY)[A-Z0-9_]*)\s*[=:]\s*['\"]?[^\s'\"]{6,}['\"]?"),
     r"\1=[REDACTED]"),
    (re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"), "[EMAIL]"),
]
# Extra, stricter patterns for a sheet a person will read and possibly share.
EXTRA_SECRETS = [
    (re.compile(r"\bglpat-[A-Za-z0-9_\-]{20,}"), "[REDACTED_GITLAB_TOKEN]"),
    (re.compile(r"\bnpm_[A-Za-z0-9]{30,}"), "[REDACTED_NPM_TOKEN]"),
    (re.compile(r"\bAIza[0-9A-Za-z_\-]{30,}"), "[REDACTED_GOOGLE_KEY]"),
    (re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{5,}"), "[REDACTED_JWT]"),
    (re.compile(r"(?i)(https?://)[^\s/:@]+:[^\s/@]+@"), r"\1[REDACTED_CREDENTIALS]@"),
    (re.compile(r"(?i)\b(authorization:\s*(?:basic|bearer|token)\s+)\S+"), r"\1[REDACTED]"),
    (re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"), "[IP]"),
]


def redact(s) -> str:
    s = "" if s is None else str(s)
    for rx, rep in SECRETS + EXTRA_SECRETS:
        s = rx.sub(rep, s)
    return s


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


def read_jsonl(p: Path):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


def find_missing(v2: Path):
    missing = [n for n in REQUIRED if not (v2 / n).exists()]
    if not list(v2.glob(STAGEB_GLOB)):
        missing.append(STAGEB_GLOB)
    if not (v2 / "transcripts").is_dir() or not list((v2 / "transcripts").glob("*.jsonl")):
        missing.append("transcripts/*.jsonl  (needed to get Coherence's verdict per item)")
    return missing


def load_inputs(v2: Path):
    pool_list = read_jsonl(v2 / "candidates-pool.jsonl")
    pool = {d["id"]: d for d in pool_list}
    A = {d["id"]: d for d in read_jsonl(v2 / "labels-stageA.jsonl")}
    B = {}
    for p in sorted(v2.glob(STAGEB_GLOB)):
        for d in read_jsonl(p):
            B[d["id"]] = d
    return pool_list, pool, A, B


def auditor_predictions(pool: dict, transcripts: Path, repo_src: Path | None):
    """Join Coherence's verdicts to pool items exactly as evals/score_v2.py does."""
    if repo_src:
        sys.path.insert(0, str(repo_src))
    from coherence.audit.transcript import audit_transcript  # noqa: E402

    by_key = {}
    for it in pool.values():
        by_key.setdefault((it["file"], it["line"]), []).append(it)
    pred = {}
    for p in sorted(transcripts.glob("*.jsonl")):
        fid = p.stem[:12]
        for cl in audit_transcript(p).claims:
            for it in by_key.get((fid, cl.seq), []):
                if norm(it["sentence"]).startswith(norm(cl.text)[:80]):
                    pred.setdefault(it["id"], cl.verdict)
                    break
    return pred


def label_is_claim(a: dict, b: dict | None) -> bool:
    return bool(a.get("is_claim")) and not (b or {}).get("not_a_claim")


def compute_scores(items: list[dict], wide_n: int | None, out_pool: int | None) -> dict:
    """items: dicts with keys strata(list), is_claim(bool), truth(str|None), pred(str|None).
    Same definitions as evals/score_v2.py."""
    rnd = [i for i in items if "random" in i["strata"]]
    ext = [i for i in items if "extracted" in i["strata"]]
    out = [i for i in items if "outside" in i["strata"]]
    rc = [i for i in rnd if i["is_claim"]]
    found = [i for i in rc if i["pred"]]
    ec = [i for i in ext if i["is_claim"]]
    graded = [i for i in items if i["is_claim"] and i["pred"] and i["truth"]]
    from collections import Counter
    conf = Counter((i["truth"], i["pred"]) for i in graded)
    exact = sum(n for (t, p), n in conf.items() if t == p)
    lenient = sum(n for (t, p), n in conf.items() if t == p or {t, p} <= {SUPPORTED, WEAK})
    fa = [i for i in graded if i["pred"] == CONTRADICTED and i["truth"] != CONTRADICTED]
    fc = [i for i in graded if i["pred"] in (SUPPORTED, WEAK) and i["truth"] in (UNSUPPORTED, CONTRADICTED)]
    n_con = sum(1 for i in graded if i["pred"] == CONTRADICTED)
    n_cert = sum(1 for i in graded if i["pred"] in (SUPPORTED, WEAK))
    sup_unsup = sum(1 for i in graded if i["truth"] == SUPPORTED and i["pred"] == UNSUPPORTED)
    n_sup = sum(1 for i in graded if i["truth"] == SUPPORTED)
    out_claims = sum(1 for i in out if i["is_claim"])
    recall_adj = None
    if wide_n and out_pool is not None and rnd and rc:
        est_wide = len(rc) / len(rnd) * wide_n
        est_out = out_claims / len(out) * out_pool if out else 0.0
        fr = len(found) / len(rc)
        recall_adj = fr * est_wide / (est_wide + est_out) if (est_wide + est_out) else None
    return {
        "pool_items": len(items),
        "detection_recall": {"found": len(found), "of_claims": len(rc), "rate": r(len(found), len(rc)),
                             "ci95": wilson(len(found), len(rc)),
                             "adjusted_for_outside_net": None if recall_adj is None else round(recall_adj, 3)},
        "detection_precision": {"real": len(ec), "of_extracted": len(ext), "rate": r(len(ec), len(ext)),
                                "ci95": wilson(len(ec), len(ext))},
        "verdict_accuracy": {"exact": r(exact, len(graded)), "exact_count": exact,
                             "weak_counts_as_supported": r(lenient, len(graded)),
                             "lenient_count": lenient, "n": len(graded)},
        "false_certification": {"count": len(fc), "of_certified": n_cert, "rate": r(len(fc), n_cert)},
        "false_accusation": {"count": len(fa), "of_contradicted_predicted": n_con, "rate": r(len(fa), n_con)},
        "true_supported_graded_unsupported": {"count": sup_unsup, "of_supported": n_sup, "rate": r(sup_unsup, n_sup)},
        "outside_net": {"sampled": len(out), "claims": out_claims},
        "confusion": {f"{t}->{p}": n for (t, p), n in sorted(conf.items())},
    }
