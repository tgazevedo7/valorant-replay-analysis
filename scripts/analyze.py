import os,sys,json,re,collections,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib2 import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
OUT=D; summ={}
meta=json.load(open(f'{D}/meta.json')); summ['meta']=meta
nr=len(S['rounds']); res=[S['rounds'][i] for i in sorted(S['rounds'])]
myteam=team.get(ME); summ['me']=dict(agent=agent(ME),team=myteam)
summ['score']={t:sum(1 for u in res if u.get('WinningTeam')==t) for t in ('Blue','Red')}
summ['first_role']=next((tr['TeamRole'] for tr in res[0]['TeamResults'] if tr['TeamName']==myteam),None)
# scoreboard
K=sorted([k for k in kills if k[2] is not None]); deaths=collections.Counter(k[2] for k in K); kc=collections.Counter(k[1] for k in K)
summ['board']=sorted([dict(p=LABEL[a],k=kc[a],d=deaths[a],me=a==ME) for a in ps],key=lambda r:-r['k'])
# per round for me
dt=collections.defaultdict(dict)
for t,k,v,ri in K: dt[v][rnd(t)]=t
def alive(a,t):
    d=dt[a].get(rnd(t)); return d is None or d>t
pr=[]
for i,u in enumerate(res):
    pr.append(dict(r=i+1,won=u.get('WinningTeam')==myteam,k=sum(1 for t,k,v,ri in K if k==ME and rnd(t)==i),died=i in dt[ME],how=u.get('RoundResult')))
summ['rounds']=pr
# duels
SH=json.load(open(f'{D}/shots.json')); shots_by=collections.defaultdict(list)
for t,p,_,_,eq in SH:
    if p: shots_by[p].append(t)
for p in shots_by: shots_by[p].sort()
def sin(p,a,b):
    L=shots_by.get(p,[]); i=np.searchsorted(L,a); j=np.searchsorted(L,b,side='right'); return L[i:j]
fh=collections.defaultdict(dict)
for t,me,o,ri,fld in hits:
    if o is not None: fh[(me,o,ri)].setdefault(fld,t)
ks={(k,v,ri) for t,k,v,ri in kills}
duels=[]
for (me,o,ri),d in fh.items():
    if team.get(me)==team.get(o): continue
    tcr=min(d.values()); cand=[]
    for sh,tg in ((me,o),(o,me)):
        for t in sin(sh,tcr-2500,tcr+150):
            e=aim_err(sh,tg,t)
            if e and np.hypot(e[0],e[1])<8: cand.append((t,sh)); break
    if not cand: continue
    te,who=min(cand); e3=aim_err(me,o,te-300)
    if not e3: continue
    mf=[t for t in sin(me,te,tcr+150) if (lambda x: x and np.hypot(x[0],x[1])<8)(aim_err(me,o,t))]
    rec=dict(p=me,o=o,r=rnd(te),te=te,oppfirst=who==o,err=float(np.hypot(e3[0],e3[1])),yaw=float(abs(e3[0])),vert=float(e3[1]),dist=float(e3[2]),won=(me,o,ri) in ks,lost=(o,me,ri) in ks)
    if mf:
        A=state_at(me,mf[0]); rec['spd']=float(np.hypot(A[7],A[8]))
    duels.append(rec)
lob=[]
for a in ps:
    L=[x for x in duels if x['p']==a]
    if not L: continue
    dec=[x for x in L if x['won'] or x['lost']]
    lob.append(dict(p=LABEL[a],me=a==ME,n=len(L),err=float(np.median([x['err'] for x in L])),vert=float(np.median([abs(x['vert']) for x in L])),on3=float(np.mean([x['err']<=3 for x in L])),shotfirst=float(np.mean([not x['oppfirst'] for x in L])),win=float(np.mean([x['won'] for x in dec])) if dec else None))
summ['lobby_aim']=sorted(lob,key=lambda r:r['err'])
def grp(L):
    if not L: return None
    sp=[x['spd'] for x in L if 'spd' in x]
    return dict(n=len(L),err=float(np.median([x['err'] for x in L])),yaw=float(np.median([x['yaw'] for x in L])),vert=float(np.median([x['vert'] for x in L])),oppfirst=float(np.mean([x['oppfirst'] for x in L])),spd=float(np.median(sp)) if sp else None,moving=float(np.mean(np.array(sp)>150)) if sp else None)
mine=[x for x in duels if x['p']==ME]
json.dump(mine,open(f'{D}/mine_duels.json','w'))
summ['aim_won']=grp([x for x in mine if x['won']]); summ['aim_lost']=grp([x for x in mine if x['lost']])
summ['lost_duels']=[dict(r=x['r']+1,o=LABEL[x['o']],err=round(x['err'],1),oppfirst=x['oppfirst'],spd=round(x.get('spd',-1))) for x in sorted(mine,key=lambda x:x['te']) if x['lost']]
# sense
allk=[]
for t,k,v,ri in K:
    r=rnd(t); rk=[x for x in K if rnd(x[0])==r]
    V=state_at(v,t); mates=[a for a in ps if team.get(a)==team.get(v) and a!=v and alive(a,t-1)]
    dm=[np.hypot(state_at(a,t)[2]-V[2],state_at(a,t)[3]-V[3]) for a in mates if state_at(a,t) is not None]
    allk.append(dict(t=t,r=r,killer=k,victim=v,first=rk[0][0]==t,traded=any(x[2]==k and t<x[0]<=t+3000 for x in rk),
        mine=sum(alive(a,t-1) for a in ps if team.get(a)==team.get(v)),theirs=sum(alive(a,t-1) for a in ps if team.get(a)!=team.get(v)),
        dmate=float(min(dm)) if dm else None,secs=(t-R[r][0])/1000 if r is not None else None,pos=[float(V[2]),float(V[3])]))
md=[x for x in allk if x['victim']==ME]
summ['deaths']=[dict(r=x['r']+1,secs=round(x['secs']),killer=LABEL[x['killer']],sit=f"{x['mine']} x {x['theirs']}",dmate=None if x['dmate'] is None else round(x['dmate']/100),traded=x['traded'],first=x['first']) for x in md]
summ['opening_kills']=sum(1 for x in allk if x['killer']==ME and x['first'])
near=[]
for x in allk:
    if team.get(x['victim'])==myteam and x['victim']!=ME and alive(ME,x['t']-1):
        Mx=state_at(ME,x['t'])
        if Mx is not None and np.hypot(Mx[2]-x['pos'][0],Mx[3]-x['pos'][1])<2000:
            near.append(any(y['killer']==ME and y['victim']==x['killer'] and x['t']<y['t']<=x['t']+3000 for y in allk))
summ['trade_chances']=len(near); summ['trades_given']=sum(near)
summ['team_trade_rate']={tn:float(np.mean([x['traded'] for x in allk if team.get(x['victim'])==tn])) for tn in ('Blue','Red')}
# abilities
code_me=code(ME); ab=collections.defaultdict(collections.Counter)
for t,a,arch,loc in E['spawns']:
    if arch and f'_{code_me}_' in arch and '_PC_C' not in arch:
        r=rnd(t); m=re.search(rf'_{code_me}_([A-Z0-9]+)_',arch)
        if r is not None and m: ab['1º tempo' if r<12 else '2º tempo'][f"{m.group(1)}:{arch.replace('Default__','')}"]+=1
summ['abilities']={h:dict(c) for h,c in ab.items()}
w=collections.defaultdict(collections.Counter)
for t,p,_,_,eq in SH:
    if p==ME and rnd(t) is not None: w[rnd(t)+1][json.loads(eq).get('name')]+=1
summ['weapons']={r:c.most_common(1)[0][0] for r,c in w.items()}
json.dump(summ,open(f'{OUT}/summary.json','w'),ensure_ascii=False,indent=1,default=str)
# images
P=M[np.isin(M[:,1],list(ps_pawn.values()))]
H,xe,ye=np.histogram2d(P[:,2],P[:,3],bins=400)
plants=collections.defaultdict(list); bl={a:loc for t,a,arch,loc in E['spawns'] if arch and 'TimedBomb' in arch}
for a,s in E['site'].items():
    if bl.get(a): plants['ABC'[s]].append((bl[a]['x'],bl[a]['y']))
def base(ax):
    ax.imshow(np.log1p(H.T),origin='lower',extent=[xe[0],xe[-1],ye[0],ye[-1]],cmap='Greys',alpha=.55)
    for k,v in plants.items():
        v=np.mean(v,axis=0); ax.text(v[0],v[1],k,fontsize=18,color='#b07d00',ha='center',va='center',alpha=.7,weight='bold')
    ax.set_xticks([]);ax.set_yticks([])
n=len(md); cols=4; rows_=max(1,int(np.ceil(n/cols)))
fig,axs=plt.subplots(rows_,cols,figsize=(16,4*rows_)); axs=np.array(axs).ravel()
for i,x in enumerate(md):
    ax=axs[i]; base(ax); t=x['t']
    for a in ps:
        if not alive(a,t-1): continue
        st=state_at(a,t)
        if st is None: continue
        col='#1f6feb' if team.get(a)==myteam else '#d1242f'
        if a in (ME,x['killer']):
            arr=by_guid[ps_pawn[a]]; m=(arr[:,0]>t-4000)&(arr[:,0]<=t); ax.plot(arr[m,2],arr[m,3],color=col,lw=1.5,alpha=.7)
        ax.scatter(st[2],st[3],s=160 if a==ME else 60,c=col,edgecolors='gold' if a==ME else 'white',linewidths=2.5 if a==ME else .5,zorder=5)
        y=np.radians(st[5]); ax.plot([st[2],st[2]+600*np.cos(y)],[st[3],st[3]+600*np.sin(y)],color=col,lw=1,alpha=.8)
    Kp=state_at(x['killer'],t); Mp=state_at(ME,t)
    ax.annotate('',xy=(Mp[2],Mp[3]),xytext=(Kp[2],Kp[3]),arrowprops=dict(arrowstyle='->',color='black',lw=1.5))
    ax.set_title(f"R{x['r']+1} · {x['secs']:.0f}s · por {LABEL[x['killer']].split(' (')[0]} · {x['mine']}x{x['theirs']}"+(' · trade' if x['traded'] else ''),fontsize=11)
for j in range(n,len(axs)): axs[j].axis('off')
plt.tight_layout(); plt.savefig(f'{OUT}/deaths.png',dpi=70); plt.close('all')
print(json.dumps({k:summ[k] for k in ('me','score','first_role','opening_kills','trade_chances','trades_given')},ensure_ascii=False))
