import sys,os,json,base64,re,io,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib2 import *
from mapinfo import get as getmap
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
OUTF=sys.argv[1]
H_=json.load(open(f'{D}/header.json')); S2=json.load(open(f'{D}/summary.json'))
myteam=team.get(ME)
order=sorted(ps,key=lambda a:(team.get(a)!=myteam, a!=ME, agent(a)))
idx={a:i for i,a in enumerate(order)}
players=[dict(n=agent(a),c=code(a),t='me' if team.get(a)==myteam else 'op',me=a==ME) for a in order]
FPS=10; t_start=max(0,R[0][0]-35000); t_end=R[-1][1]+6000
grid=np.arange(t_start,t_end,1000//FPS); nf=len(grid)
P=np.zeros((nf,len(order),3),np.int16)
for a in order:
    arr=by_guid.get(ps_pawn.get(a))
    if arr is None: continue
    i=np.clip(np.searchsorted(arr[:,0],grid,side='right')-1,0,len(arr)-1)
    P[:,idx[a],0]=np.clip(arr[i,2],-32000,32000); P[:,idx[a],1]=np.clip(arr[i,3],-32000,32000)
    P[:,idx[a],2]=np.round(((arr[i,5]+180)%360-180)*100).astype(np.int16)
# background
Pa=M[np.isin(M[:,1],list(ps_pawn.values()))]
xs,ys=Pa[:,2],Pa[:,3]; pad=600
ext=[float(xs.min()-pad),float(xs.max()+pad),float(ys.min()-pad),float(ys.max()+pad)]
Hh,_,_=np.histogram2d(xs,ys,bins=[500,500],range=[ext[:2],ext[2:]])
img=np.log1p(Hh.T)[::-1]; img=img/img.max()
fig=plt.figure(figsize=(6,6*(ext[3]-ext[2])/(ext[1]-ext[0])),dpi=150); ax=fig.add_axes([0,0,1,1]); ax.axis('off')
rgba=np.zeros(img.shape+(4,)); rgba[...,0:3]=1; rgba[...,3]=np.clip(img*1.6,0,1)*0.9
ax.imshow(rgba,extent=ext,aspect='auto'); buf=io.BytesIO(); fig.savefig(buf,format='png',transparent=True); plt.close(fig)
bg='data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()
rounds=[]
for i,(s,e) in enumerate(R):
    u=S['rounds'].get(i,{}); rounds.append(dict(s=int(s),e=int(e),w=u.get('WinningTeam')==myteam,how=u.get('RoundResult')))
K=[[int(t),idx[k],idx[v]] for t,k,v,ri in sorted(kills) if k in idx and v in idx]
SH=json.load(open(f'{D}/shots.json')); WL=[]; shots=[]
for t,p_,_,_,eq in SH:
    if p_ not in idx: continue
    w=json.loads(eq).get('name') or '?'
    if w not in WL: WL.append(w)
    shots.append([int(t),idx[p_],WL.index(w)])
blinds=[]
if os.path.exists(f'{D}/blinds.json'):
    pawn2ps={v:k for k,v in ps_pawn.items()}
    for b in json.load(open(f'{D}/blinds.json'))['blinds']:
        v=pawn2ps.get(b['victim'])
        if v in idx and b['dur']>=0.3: blinds.append([int(b['t']),idx[v],round(b['dur'],2),'Paprika_Q' in b['cfg']])
from abil2d import build,flashes
abil=build(idx,t_start,t_end); fl=flashes(idx,t_start,t_end)
cm=code(ME); _old=[]
for t,a,arch,loc in E['spawns']:
    if arch and f'_{cm}_' in arch and '_PC_C' not in arch and loc and (abs(loc['x'])+abs(loc['y']))>1 and t_start<=t<=t_end:
        m=re.search(rf'_{cm}_([A-Z0-9]+)_',arch)
        pass
plants=[[int(t),round(loc['x']),round(loc['y'])] for t,a,arch,loc in E['spawns'] if arch and 'TimedBomb' in arch and loc]
mi=getmap(H_.get('map_code',''))
near=lambda x,y: (min(mi['callouts'],key=lambda c:(c[1]-x)**2+(c[2]-y)**2)[0].strip() if mi and mi['callouts'] else '')
mom=[]
for t,k,v in K:
    r=rnd(t); rr=(r or 0)+1
    if v==idx[ME]:
        st=state_at(ME,t); loc=f' em {near(st[2],st[3])}' if st is not None and near(st[2],st[3]) else ''
        mom.append([t,f'R{rr} · você morreu para {players[k]["n"]}{loc}','death'])
    elif k==idx[ME]: mom.append([t,f'R{rr} · você matou {players[v]["n"]}','kill'])
md=json.load(open(f'{D}/mine_duels.json'))
for x in md:
    if x['lost'] and x.get('spd',0)>150: mom.append([int(x['te']),f'R{x["r"]+1} · duelo perdido atirando a {round(x["spd"])} u/s','moving'])
for b in blinds:
    if b[1]==idx[ME] and b[3] and b[2]>=0.5: mom.append([b[0],f'R{(rnd(b[0]) or 0)+1} · sua bang te cegou ({b[2]} s)','selfblind'])
# controle confirmado (puxao, tontura, ult) direto do replay
import gzip
ctrl=[]
try:
    INSTM={o['a']:o.get('inst') for o in json.load(open(f'{D}/abil_all.json'))['abil']}
except Exception: INSTM={}
stops={}; cevs=[]
if os.path.exists(f'{D}/extra.ndjson.gz'):
    with gzip.open(f'{D}/extra.ndjson.gz','rb') as f:
        for line in f:
            h=line[:500]
            if b'NetMulticastApplyForceModule' in h and (b'ContinuousPull' in line or b'Paprika_Levitate' in line):
                o=json.loads(line); p=o['payload']; ch=(p.get('Character') or {}).get('net_guid'); src=(p.get('Source') or {}).get('net_guid')
                kind='pull' if b'ContinuousPull' in line else 'lift'
                cevs.append((o['time_ms'],ch,kind,INSTM.get(src),int((p.get('Duration') or (0.8 if kind=='pull' else 4))*1000)))
            elif b'MulticastPlayContinuousEffect' in h and b'ConcussedWavy' in line:
                o=json.loads(line); p=o['payload']; ctx=None
                for fo in p.get('FunctionObjectValues') or []:
                    if (fo.get('Name') or {}).get('TagName')=='FXC.EffectContext': ctx=(fo.get('Value') or {}).get('net_guid')
                cevs.append((o['time_ms'],o['actor_net_guid'],'conc',ctx,(o['actor_net_guid'],p.get('EffectId'))))
            elif b'MulticastStopContinuousEffect' in h:
                o=json.loads(line); p=o['payload']; stops[(o['actor_net_guid'],p.get('EffectId'))]=o['time_ms']
for t,ch,kind,cpawn,dur in cevs:
    v=pawn_ps.get(ch); c=pawn_ps.get(cpawn)
    if v not in idx or not (t_start<=t<=t_end): continue
    if kind=='conc':
        st=stops.get(dur); dur=min(max((st-t) if st else 2500,500),6000)
    ctrl.append([int(t),idx[v],kind,int(dur),idx.get(c,-1)])
ctrl.sort(); seenm=set()
for t,v,kind,dur,c in ctrl:
    rr=(rnd(t) or 0)+1; key=(kind,v,t//1500)
    if key in seenm: continue
    seenm.add(key)
    if c==idx[ME] and v!=idx[ME]:
        txt={'pull':'seu puxão pegou','conc':'sua tontura pegou','lift':'sua ult levantou'}[kind]
        mom.append([t,f'R{rr} · {txt} {players[v]["n"]}','ctrl'])
    elif v==idx[ME] and c!=idx[ME] and c>=0:
        txt={'pull':'você foi puxado por','conc':'você ficou tonto por','lift':'você foi levantado por'}[kind]
        mom.append([t,f'R{rr} · {txt} {players[c]["n"]}','ctrl'])
mom.sort()
# mortes com kit na mao (cargas no instante da morte)
if os.path.exists(f'{D}/extra_an.json'):
    for d in json.load(open(f'{D}/extra_an.json')).get('mydeaths',[]):
        it=[n for n,ok in (('bang',d.get('Q',0)>0),('puxão',d.get('E',0)>0),('ult',d.get('ult'))) if ok]
        if d.get('ult') or d.get('Q',0)>0:
            mom.append([int(d['t']),f"R{(d.get('r') or 0)+1} · morreu com {', '.join(it[:-1])+' e '+it[-1] if len(it)>1 else it[0]} na mão",'kit'])
    mom.sort()
sc=S2['score']; opp='Red' if myteam=='Blue' else 'Blue'
out=dict(id=os.path.basename(D),map=H_['map'],date=H_['date'],patch=H_['patch'],agent=agent(ME),score=[sc[myteam],sc[opp]],players=players,ext=ext,bg=bg,
  fps=FPS,t0=int(t_start),nf=int(nf),pos=base64.b64encode(P.tobytes()).decode(),rounds=rounds,kills=K,shots=shots,blinds=blinds,abil=abil,plants=plants,moments=mom,mm=mi,weapons=WL,flashes=fl,ctrl=ctrl)
json.dump(out,open(OUTF,'w'),separators=(',',':'),ensure_ascii=False)
print(os.path.basename(D),H_['map'],nf,'frames',round(os.path.getsize(OUTF)/1e6,2),'MB','moments',len(mom),'abil',len(abil),'blinds',len(blinds))
