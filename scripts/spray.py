import sys,os,json,collections,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib2 import *
RIFLES={'Vandal','Phantom'}
SH=json.load(open(f'{D}/shots.json'))
by=collections.defaultdict(list)
for t,p,_,_,eq in SH:
    w=json.loads(eq).get('name')
    if p in ps and w in RIFLES: by[p].append(t)
kl=sorted(kills); dt=collections.defaultdict(dict)
for t,k,v,ri in kl: dt[v][rnd(t)]=t
def alive(a,t):
    d=dt[a].get(rnd(t)); return d is None or d>t
seqs=[]
for p,L in by.items():
    L.sort(); cur=[L[0]]
    groups=[]
    for t in L[1:]:
        if t-cur[-1]<=180: cur.append(t)
        else: groups.append(cur); cur=[t]
    groups.append(cur)
    for g in groups:
        t0=g[0]; best=None
        for o in ps:
            if team.get(o)==team.get(p) or not alive(o,t0): continue
            e=aim_err(p,o,t0)
            if e is None: continue
            err=float(np.hypot(e[0],e[1]))
            if err<10 and (best is None or err<best[1]): best=(o,err,float(e[2]))
        if not best: continue
        o,err,dist=best
        sp=[np.hypot(*state_at(p,t)[7:9]) for t in g]
        kill=any(k[1]==p and k[2]==o and t0<=k[0]<=g[-1]+400 for k in kl)
        seqs.append(dict(p=p,me=p==ME,n=len(g),dist=dist,err=err,spd0=float(sp[0]),spdm=float(np.mean(sp)),kill=kill,t=t0,r=(rnd(t0) or 0)+1))
json.dump(seqs,open(f'{D}/seqs.json','w'))
m=[s for s in seqs if s['me']]
print(D[-8:],'seqs',len(seqs),'mine',len(m))
