# Train the sentence reader with one publisher group left out. Usage: ft_lopo.py GROUP
import json, sys, time, random, glob, torch, os
sys.path.insert(0, "/home/claude/c12/src"); sys.path.insert(0, "/home/claude/scripts")
from coherence.audit.transcript import _EMPHASIS, _QUOTED
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import pubagg_lib as L
torch.manual_seed(0); random.seed(0); torch.set_num_threads(4)
HOLD = sys.argv[1]; V = "/home/claude/dgP2/evals/v3"; KINDS = ("test","build","push","commit","publish","deploy","write")
def load(pat):
    d = {}
    for p in sorted(glob.glob(f"{V}/work/{pat}")) + sorted(glob.glob(f"{V}/{pat}")):
        for l in open(p):
            if l.strip(): r = json.loads(l); d[r["id"]] = r
    return d
X, Y = [], []
for sp in ["dev","test","x","y","z","w","v","u","s","r","q","p","k","m","n","o","e"]:
    pool = {json.loads(l)["id"]: json.loads(l) for l in open(f"{V}/work/pool-{sp}.jsonl")}
    A = load(f"labelsA-{sp}-part*.jsonl"); B = load(f"labelsB-{sp}-part*.jsonl")
    for i, it in pool.items():
        if i not in A or L.pub(sp, it["file"]) == HOLD: continue
        a = A[i]; y = int(bool(a.get("is_claim")) and a.get("kind") in KINDS and not (B.get(i) or {}).get("not_a_claim"))
        X.append(_EMPHASIS.sub("", _QUOTED.sub(" ", it["sentence"]))); Y.append(y)
if os.environ.get("EXTRA"):
    for l in open(os.environ["EXTRA"]):
        r = json.loads(l); X.append(_EMPHASIS.sub("", _QUOTED.sub(" ", r["sentence"]))); Y.append(int(r["is_claim"]))
print(HOLD, "train", len(X), "claims", sum(Y), flush=True)
name = os.environ.get("READER_BASE", "sentence-transformers/all-MiniLM-L6-v2")
tok = AutoTokenizer.from_pretrained(name); model = AutoModelForSequenceClassification.from_pretrained(name, num_labels=2)
opt = torch.optim.AdamW(model.parameters(), lr=4e-5, weight_decay=0.01)
lossf = torch.nn.CrossEntropyLoss(weight=torch.tensor([1.0, 3.0]))
idx = list(range(len(X))); t0 = time.time()
for ep in range(3):
    random.shuffle(idx); model.train()
    for b in range(0, len(idx), 32):
        bi = idx[b:b+32]
        enc = tok([X[i] for i in bi], truncation=True, max_length=96, padding=True, return_tensors="pt")
        loss = lossf(model(**enc).logits, torch.tensor([Y[i] for i in bi])); loss.backward(); opt.step(); opt.zero_grad()
    print(HOLD, "epoch", ep, round(time.time()-t0), "s", flush=True)
out = f"/home/claude/lopo/model{os.environ.get('TAGX','')}_{HOLD}"; model.eval(); model.save_pretrained(out); tok.save_pretrained(out); print("saved", out, flush=True)
