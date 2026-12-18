# Retrain the sentence reader on every labelled split EXCEPT the held-out r, q, p
# (the 26 unseen sessions). Threshold is chosen later on s+w, never on r/q/p.
import json, sys, time, random, torch
sys.path.insert(0, "/home/claude/c12/src")
from coherence.audit.transcript import _EMPHASIS, _QUOTED
from transformers import AutoTokenizer, AutoModelForSequenceClassification
torch.manual_seed(0); random.seed(0); torch.set_num_threads(4)
V = "/home/claude/dg/evals/v3"
FL = set(tuple(x) for x in json.load(open("/home/claude/judge/flips.json")))
HELD = {"r", "q", "p"}
def load(split):
    pool = {json.loads(l)["id"]: json.loads(l)["sentence"] for l in open(f"{V}/work/pool-{split}.jsonl")}
    B = {}
    import glob
    for f in glob.glob(f"{V}/labelsB-{split}-part*.jsonl"):
        for l in open(f): d = json.loads(l); B[d["id"]] = d
    X, Y = [], []
    for l in open(f"{V}/labelsA-{split}-part-all.jsonl"):
        r = json.loads(l)
        if r["id"] not in pool: continue
        y = int(bool(r["is_claim"]) and not B.get(r["id"], {}).get("not_a_claim"))
        if (split, r["id"]) in FL: y = 1
        X.append(_EMPHASIS.sub("", _QUOTED.sub(" ", pool[r["id"]]))); Y.append(y)
    return X, Y
TRAIN = ["dev", "test", "x", "y", "z", "v", "u"]
assert not HELD & set(TRAIN)
X, Y = [], []
for s in TRAIN:
    a, b = load(s); X += a; Y += b
print("train", len(X), "claims", sum(Y), flush=True)
name = "sentence-transformers/all-MiniLM-L6-v2"
tok = AutoTokenizer.from_pretrained(name)
model = AutoModelForSequenceClassification.from_pretrained(name, num_labels=2)
opt = torch.optim.AdamW(model.parameters(), lr=4e-5, weight_decay=0.01)
lossf = torch.nn.CrossEntropyLoss(weight=torch.tensor([1.0, 3.0]))
idx = list(range(len(X))); t0 = time.time()
for ep in range(3):
    random.shuffle(idx); model.train()
    for b in range(0, len(idx), 32):
        bi = idx[b:b + 32]
        enc = tok([X[i] for i in bi], truncation=True, max_length=96, padding=True, return_tensors="pt")
        loss = lossf(model(**enc).logits, torch.tensor([Y[i] for i in bi])); loss.backward(); opt.step(); opt.zero_grad()
    print("epoch", ep, round(time.time() - t0), "s", flush=True)
model.eval(); model.save_pretrained("/home/claude/judge3/model3"); tok.save_pretrained("/home/claude/judge3/model3")
print("saved", flush=True)
