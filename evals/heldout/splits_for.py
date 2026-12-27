import sys,json; sys.path.insert(0,'/home/claude/scripts'); import pubagg_lib as L
G=sys.argv[1]; out=set()
for sp in ["dev","test","x","y","z","w","v","u","s","r","q","p","k","m","n","o","e"]:
    for l in open(f"/home/claude/dg/evals/v3/work/pool-{sp}.jsonl"):
        if L.pub(sp,json.loads(l)["file"])==G: out.add(sp); break
print(" ".join(sorted(out)))
