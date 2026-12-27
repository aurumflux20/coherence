import json,sys,glob,collections,math
P=json.load(open('/home/claude/klab/publisher-map.json'))
GROUP={'T0X1N':'neurips-repro','Neurips-2026-MLIntern-Repro':'neurips-repro','Sokheng':'neurips-repro','Viraj-Sawad':'neurips-repro','MissawB':'neurips-repro','KryptosK':'neurips-repro','avaliev':'neurips-repro','asivakumar':'neurips-repro','sashsutton':'neurips-repro',
 'JohnBeanerson':'trace-commons'}
def pub(sp,f):
    p=P.get(f"{sp}|{f}") or P.get(f"{sp}|{f[:3]}") or '?'
    p=GROUP.get(p,p)
    return p if p in BIG else 'other'
BIG={'rs545837','owenqwenllmwine','Infatoshi','armand0e','CooperBench','crispwisp','WaynnEugene','neurips-repro','AlinCiocan','trace-commons'}
def wilson(k,n):
    if n==0: return (None,None)
    z=1.96;ph=k/n;d=1+z*z/n;c=ph+z*z/(2*n);r=z*math.sqrt(ph*(1-ph)/n+z*z/(4*n*n))
    return (round((c-r)/d*100),round((c+r)/d*100))
C=collections.Counter();F=collections.Counter();E=collections.Counter();R=collections.Counter()
for f in glob.glob(sys.argv[1]+'/*.json'):
    sp=f.split('/')[-1][:-5]; d=json.load(open(f)); found=set(d['found'])
    for i,fl in d['claims']: p=pub(sp,fl); C[p]+=1; F[p]+=i in found
    for i,fl,ic in d['ext']: p=pub(sp,fl); E[p]+=1; R[p]+=ic
    for fl,ic in d['x']: p=pub(sp,fl); E[p]+=1; R[p]+=ic
tot=lambda X:sum(X.values())
for p in sorted(C,key=lambda p:-C[p])+['ALL']:
    c,f,e,r=(tot(C),tot(F),tot(E),tot(R)) if p=='ALL' else (C[p],F[p],E[p],R[p])
    print(f"{p:16s} recall {f}/{c} = {100*f/max(c,1):.0f}% {wilson(f,c)}  precision {r}/{e} = {100*r/max(e,1):.0f}% {wilson(r,e)}")
