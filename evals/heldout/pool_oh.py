# Pool of OpenHands (SWE-Gym, MIT) assistant sentences for TRAINING ONLY, picked where rules and the reader disagree.
import json, re, sys, os, random, pyarrow.parquet as pq
os.environ["HF_HUB_OFFLINE"] = "1"; os.environ["COHERENCE_READER_MODEL"] = ""
sys.path.insert(0, "/home/claude/c12/src"); sys.path.insert(0, "/home/claude/dg/evals")
import coherence.audit.transcript as T
from extract import SPLIT
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
rows = []
for ri, r in enumerate(pq.read_table('/home/claude/oth/oh.parquet').to_pylist()):
    for mi, m in enumerate(r['messages']):
        if m['role'] != 'assistant': continue
        txt = m['content'] if isinstance(m['content'], str) else json.dumps(m['content'])
        prose = re.split(r'<function=', txt)[0].strip()
        for si, s in enumerate(SPLIT.split(prose)):
            s = s.strip()
            if 8 <= len(s) <= 400: rows.append(dict(id=f"h{ri:03d}-{mi:03d}-{si:02d}", sentence=s))
print("sentences", len(rows))
tok = AutoTokenizer.from_pretrained("/home/claude/judge3/model3"); mdl = AutoModelForSequenceClassification.from_pretrained("/home/claude/judge3/model3").eval()
torch.set_num_threads(4)
texts = [T._EMPHASIS.sub("", T._QUOTED.sub(" ", r["sentence"])) for r in rows]
sc = []
for i in range(0, len(texts), 128):
    enc = tok(texts[i:i+128], truncation=True, max_length=96, padding=True, return_tensors="pt")
    with torch.no_grad(): sc += torch.softmax(mdl(**enc).logits, -1)[:, 1].tolist()
for r, s in zip(rows, sc): r["reader"] = s; r["rule"] = bool(T.sentence_claims(r["sentence"])[0])
dis = [r for r in rows if r["rule"] != (r["reader"] >= 0.5)]
both = [r for r in rows if r["rule"] and r["reader"] >= 0.5]
mid = [r for r in rows if not r["rule"] and 0.1 <= r["reader"] < 0.5]
print("disagree", len(dis), "both", len(both), "uncertain", len(mid))
random.seed(20261227)
pick = dis[:] if len(dis) <= 700 else random.sample(dis, 700)
pick += random.sample(both, min(150, len(both))) + random.sample(mid, min(150, len(mid)))
seen = set(); out = []
for r in pick:
    k = r["sentence"].lower()
    if k in seen: continue
    seen.add(k); out.append(r)
random.shuffle(out)
with open("/home/claude/oth/pool-h.jsonl", "w") as f:
    for i, r in enumerate(out): f.write(json.dumps(dict(r, pid=f"h{i:04d}")) + "\n")
print("picked", len(out))
