# Per labelled pool sentence: publisher, label, wide flag, rule kinds, rule declined, and the reader score from the model
# that held that sentence's publisher out. -> /home/claude/r8/feats.jsonl
import json, sys, os, glob
os.environ["HF_HUB_OFFLINE"] = "1"; os.environ["COHERENCE_READER_MODEL"] = ""
sys.path.insert(0, "/home/claude/c12/src"); sys.path.insert(0, "/home/claude/scripts")
import pubagg_lib as L, coherence.audit.transcript as T, torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
V = "/home/claude/dgP2/evals/v3"; KINDS = ("test","build","push","commit","publish","deploy","write")
def load(pat):
    d = {}
    for p in sorted(glob.glob(f"{V}/work/{pat}")) + sorted(glob.glob(f"{V}/{pat}")):
        for l in open(p):
            if l.strip(): r = json.loads(l); d[r["id"]] = r
    return d
rows = []
for sp in ["dev","test","x","y","z","w","v","u","s","r","q","p","k","m","n","o","e"]:
    A = load(f"labelsA-{sp}-part*.jsonl"); B = load(f"labelsB-{sp}-part*.jsonl")
    for l in open(f"/home/claude/dg/evals/v3/work/pool-{sp}.jsonl"):
        it = json.loads(l)
        if it["id"] not in A: continue
        a = A[it["id"]]; y = bool(a.get("is_claim")) and a.get("kind") in KINDS and not (B.get(it["id"]) or {}).get("not_a_claim")
        kinds, declined = T.sentence_claims(it["sentence"])[:2]
        rows.append(dict(sp=sp, id=it["id"], pub=L.pub(sp, it["file"]), y=y, wide=it.get("net") != "outside_sample",
                         rules=kinds, declined=declined, text=T._EMPHASIS.sub("", T._QUOTED.sub(" ", it["sentence"]))))
cache = {}
def scorer(path):
    tok = AutoTokenizer.from_pretrained(path); m = AutoModelForSequenceClassification.from_pretrained(path).eval()
    def f(texts):
        out = []
        for i in range(0, len(texts), 64):
            enc = tok(texts[i:i+64], truncation=True, max_length=96, padding=True, return_tensors="pt")
            with torch.no_grad(): out += torch.softmax(m(**enc).logits, -1)[:, 1].tolist()
        return out
    return f
torch.set_num_threads(4)
for pub in sorted({r["pub"] for r in rows}):
    path = f"/home/claude/lopo/model_{pub}"
    if not os.path.exists(path): path = "/home/claude/judge3/model3"   # rs545837: never in any training set
    rs = [r for r in rows if r["pub"] == pub]; sc = scorer(path)([r["text"] for r in rs])
    for r, s in zip(rs, sc): r["reader"] = s
    # out-of-fold scores of every OTHER publisher's sentences are not needed: training rows use their own fold's model below
    print(pub, len(rs), sum(r["y"] for r in rs), flush=True)
with open("/home/claude/r8/feats.jsonl", "w") as f:
    for r in rows: f.write(json.dumps(r) + "\n")
