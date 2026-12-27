import json,sys,glob,collections,math
P=json.load(open('/home/claude/klab/publisher-map.json'))
GROUP={'T0X1N':'neurips-repro','Neurips-2026-MLIntern-Repro':'neurips-repro','Sokheng':'neurips-repro','Viraj-Sawad':'neurips-repro','MissawB':'neurips-repro','KryptosK':'neurips-repro','avaliev':'neurips-repro','asivakumar':'neurips-repro','sashsutton':'neurips-repro',
 'JohnBeanerson':'trace-commons'}
def pub(sp,f):
    p=P.get(f"{sp}|{f}") or P.get(f"{sp}|{f[:3]}") or '?'
    p=GROUP.get(p,p)
    return p if p in BIG else 'other'
BIG={'rs545837','owenqwenllmwine','Infatoshi','armand0e','CooperBench','crispwisp','WaynnEugene','neurips-repro','AlinCiocan','trace-commons'}
