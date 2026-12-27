# Sentence-level detection on a held-out publisher's labelled pool sentences (fast proxy for the full audit).
# usage: fastsent.py GROUP MODEL
import json, sys, os, glob
G, MODEL = sys.argv[1], sys.argv[2]
os.environ.update(COHERENCE_READER_MODEL=MODEL, HF_HUB_OFFLINE="1", COHERENCE_READER_AGREE_THRESHOLD="0.5")
sys.path.insert(0, "/home/claude/c12/src"); sys.path.insert(0, "/home/claude/scripts")
import pubagg_lib as L
import coherence.audit.transcript as T
from coherence.audit import reader
KINDS = ("test","build","push","commit","publish","deploy","write"); V = f"/home/claude/{os.environ.get('KEY','dgP')}/evals/v3"
def load(pat):
    d = {}
    for p in sorted(glob.glob(f"{V}/work/{pat}")) + sorted(glob.glob(f"{V}/{pat}")):
        for l in open(p):
            if l.strip(): r = json.loads(l); d[r["id"]] = r
    return d
items = []
for sp in ["dev","test","x","y","z","w","v","u","s","r","q","p","k","m","n","o","e"]:
    pool = [json.loads(l) for l in open(f"{V}/work/pool-{sp}.jsonl")]
    A = load(f"labelsA-{sp}-part*.jsonl"); B = load(f"labelsB-{sp}-part*.jsonl")
    for it in pool:
        if it["id"] in A and L.pub(sp, it["file"]) == G:
            a = A[it["id"]]
            y = bool(a.get("is_claim")) and a.get("kind") in KINDS and not (B.get(it["id"]) or {}).get("not_a_claim")
            items.append((it["sentence"], y, it.get("net") != "outside_sample"))
def run(mode, thr, agree=0.5):
    os.environ["COHERENCE_READER_VETO"] = "weak" if mode == "veto" else ""
    os.environ["COHERENCE_READER_MODE"] = "agree" if mode == "veto" else mode; reader.THRESHOLD = thr; reader.AGREE_THRESHOLD = agree
    tp = fp = c = 0
    if mode == "noreader": os.environ["COHERENCE_READER_MODEL"] = ""
    else: os.environ["COHERENCE_READER_MODEL"] = MODEL
    for s, y, wide in items:
        k = bool(T.sentence_claims(s)[0])
        if wide and y: c += 1; tp += k
        if k and not y: fp += 1
    tpe = sum(1 for s, y, w in items if y and bool(T.sentence_claims(s)[0]))
    return tp, c, tpe, tpe + fp
MODES = [("agree", 0.9, 0.5), ("agree", 0.9, 0.3)]
for mode, thr, ag in MODES:
    tp, c, r, e = run(mode, thr, ag)
    print(f"{G} {mode} agree>={ag}: recall {tp}/{c} = {100*tp/max(c,1):.0f}%  precision {r}/{e} = {100*r/max(e,1):.0f}%", flush=True)
