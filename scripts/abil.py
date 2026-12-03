import sys,os,json,numpy as np,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib2 import *
KEYS={'E (puxão)':'GameObject_Paprika_E_RedirectPullArea','X (ult)':'GameObject_Paprika_X_LevitateZone'}
kl=sorted(kills)
res={}; detail=[]
for name,key in KEYS.items():
    ev=[(t,loc) for t,a,arch,loc in E['spawns'] if arch and key in arch and loc]
    uses=hit_uses=enemies=conv=0
    for t,loc in ev:
        r=rnd(t)
        if r is None: continue
        uses+=1; L=np.array([loc['x'],loc['y'],loc['z']]); hitlist=[]
        for p in ps:
            if team.get(p)==team.get(ME): continue
            arr=by_guid.get(ps_pawn.get(p))
            if arr is None: continue
            seg=arr[(arr[:,0]>=t-200)&(arr[:,0]<=t+3000)]
            if not len(seg): continue
            d=np.hypot(seg[:,2]-L[0],seg[:,3]-L[1])
            if d.min()>1200: continue
            rv=((L[0]-seg[:,2])*seg[:,7]+(L[1]-seg[:,3])*seg[:,8])/np.maximum(d,1)
            sp=np.hypot(seg[:,7],seg[:,8]); vz=seg[:,9]; zr=seg[:,4]-seg[0,4]
            ok=((sp>1000)&(rv>700))|((vz>500)&(zr>100))
            if ok.any(): hitlist.append((p,float(seg[np.argmax(ok),0])))
        if hitlist:
            hit_uses+=1; enemies+=len(hitlist)
            c=[k for k in kl if any(k[2]==p and te<=k[0]<=te+3000 for p,te in hitlist) and team.get(k[1])==team.get(ME)]
            conv+=len(c)
        detail.append(dict(ab=name,r=r+1,t=t,hit=[LABEL[p].split(' (')[0] for p,_ in hitlist],kills_after=len([k for k in kl if any(k[2]==p and te<=k[0]<=te+3000 for p,te in hitlist) and team.get(k[1])==team.get(ME)]) if hitlist else 0))
    res[name]=dict(uses=uses,hit_uses=hit_uses,enemies=enemies,kills_after=conv)
json.dump(dict(summary=res,detail=detail),open(f'{D}/abil.json','w'),ensure_ascii=False)
print(json.dumps(res,ensure_ascii=False))
