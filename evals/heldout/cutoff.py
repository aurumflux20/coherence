import json, math, numpy as np
from sklearn.linear_model import LogisticRegression
R = [json.loads(l) for l in open("/home/claude/r8/feats.jsonl")]
KINDS = ("test","build","push","commit","publish","deploy","write")
def X(r):
    s = min(max(r["reader"], 1e-6), 1 - 1e-6); lg = math.log(s / (1 - s)); rule = 1.0 if r["rules"] else 0.0
    return [lg, rule, lg * rule, 1.0 if r["declined"] else 0.0] + [1.0 if k in r["rules"] else 0.0 for k in KINDS]
def pick(scores, ys, target=0.95):
    # lowest threshold whose precision on these rows is >= target (max recall); None if never
    order = sorted(zip(scores, ys), key=lambda z: -z[0]); tp = fp = 0; best = None
    for s, y in order:
        tp += y; fp += (not y)
        if tp / (tp + fp) >= target: best = s
    return best
def score(rows, f, thr):
    c = sum(1 for r in rows if r["y"] and r["wide"]); tp = sum(1 for r in rows if r["y"] and r["wide"] and f(r) >= thr)
    e = sum(1 for r in rows if f(r) >= thr); rt = sum(1 for r in rows if r["y"] and f(r) >= thr)
    return tp, c, rt, e
pubs = sorted({r["pub"] for r in R}, key=lambda p: -sum(r["y"] for r in R if r["pub"] == p))
tot = {k: [0, 0, 0, 0] for k in ("reader", "rules", "combined", "oracle-reader", "oracle-combined")}
print(f"{'publisher':16s} {'reader alone':>22s} {'rules alone':>22s} {'combined':>22s} | {'oracle reader':>14s} {'oracle comb':>12s}")
for G in pubs:
    tr = [r for r in R if r["pub"] != G]; te = [r for r in R if r["pub"] == G]
    out = {}
    t = pick([r["reader"] for r in tr], [r["y"] for r in tr]); out["reader"] = score(te, lambda r: r["reader"], t if t is not None else 2)
    out["rules"] = score(te, lambda r: 1.0 if r["rules"] else 0.0, 0.5)
    lr = LogisticRegression(max_iter=2000, C=1.0).fit(np.array([X(r) for r in tr]), np.array([r["y"] for r in tr]))
    ptr = lr.predict_proba(np.array([X(r) for r in tr]))[:, 1]; pte = lr.predict_proba(np.array([X(r) for r in te]))[:, 1]
    for r, p in zip(te, pte): r["_c"] = p
    t = pick(list(ptr), [r["y"] for r in tr]); out["combined"] = score(te, lambda r: r["_c"], t if t is not None else 2)
    to = pick([r["reader"] for r in te], [r["y"] for r in te]); out["oracle-reader"] = score(te, lambda r: r["reader"], to if to is not None else 2)
    to = pick([r["_c"] for r in te], [r["y"] for r in te]); out["oracle-combined"] = score(te, lambda r: r["_c"], to if to is not None else 2)
    fmt = lambda v: f"{v[0]}/{v[1]}={100*v[0]/max(v[1],1):.0f}% p{100*v[2]/max(v[3],1):.0f}%"
    print(f"{G:16s} {fmt(out['reader']):>22s} {fmt(out['rules']):>22s} {fmt(out['combined']):>22s} | {100*out['oracle-reader'][0]/max(out['oracle-reader'][1],1):>13.0f}% {100*out['oracle-combined'][0]/max(out['oracle-combined'][1],1):>11.0f}%")
    for k in tot:
        for i in range(4): tot[k][i] += out[k][i]
for k, v in tot.items(): print(f"ALL {k:16s} recall {v[0]}/{v[1]} = {100*v[0]/v[1]:.1f}%  precision {v[2]}/{v[3]} = {100*v[2]/max(v[3],1):.1f}%")
