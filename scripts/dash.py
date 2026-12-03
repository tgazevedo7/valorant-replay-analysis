import sys,os,json,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib2 import *
kl=sorted(kills)
ev=[t for t,a,arch,loc in E['spawns'] if arch and 'GameObject_Paprika_4_PullBlast' in arch and rnd(t) is not None]
mydeath={rnd(t):t for t,k,v,ri in kl if v==ME}
k3=sum(1 for t in ev if any(k[1]==ME and t<=k[0]<=t+3000 for k in kl))
d3=sum(1 for t in ev if any(k[2]==ME and t<=k[0]<=t+3000 for k in kl))
# first-contact: dash in first 30s of round
early=sum(1 for t in ev if (t-R[rnd(t)][0])<30000)
both=sum(1 for t in ev if any(k[1]==ME and t<=k[0]<=t+3000 for k in kl) and any(k[2]==ME and t<=k[0]<=t+3000 for k in kl))
a=json.load(open(f'{D}/abil.json')); a['dash']=dict(uses=len(ev),kill3=k3,death3=d3,both=both,early=early)
json.dump(a,open(f'{D}/abil.json','w'),ensure_ascii=False); print(a['summary'],a['dash'])
