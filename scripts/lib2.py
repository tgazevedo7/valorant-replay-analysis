import sys
import os,pickle,json,numpy as np,collections
D=os.environ['DATA']
E=pickle.load(open(f'{D}/ev.pkl','rb')); S=pickle.load(open(f'{D}/summ.pkl','rb'))
_,ctrl=pickle.load(open(f'{D}/oe.pkl','rb')); cr2ps=pickle.load(open(f'{D}/cr2ps.pkl','rb'))
M=np.load(f'{D}/mov.npy')
ME_PUUID=os.environ.get('VRA_PUUID') or sys.exit('defina VRA_PUUID com o seu PUUID da Riot (veja o README)')
NAMES={'Wushu':'Jett','Thorne':'Sage','Wraith':'Omen','Gumshoe':'Cypher','Cable':'Deadlock','Cashew':'Tejo','Terra':'Waylay','Paprika':'Hush','Sarge':'Brimstone','Pandemic':'Viper','Phoenix':'Phoenix','Hunter':'Sova','Vampire':'Reyna','Clay':'Raze','Breach':'Breach','Killjoy':'Killjoy','Rift':'Astra','Grenadier':'KAY/O','Deadeye':'Chamber','Sprinter':'Neon','Stealth':'Yoru','Guide':'Skye','BountyHunter':'Fade','Mage':'Harbor','AggroBot':'Gekko','Sequoia':'Iso','Smonk':'Clove','Nox':'Vyse','Cashew':'Tejo','Terra':'Waylay','Iris':'Miks','Pine':'Veto','Aggrobot':'Gekko'}
ps=S['ps']; sub2ps={p['Subject']:a for a,p in ps.items()}
# um jogador as vezes nao tem OwnerExclusivePlayerInfo: liga por eliminacao o unico controlador e o unico jogador que sobraram
_un=[c for c in set(x[1] for x in E['crev']) if c not in cr2ps]; _mp=[a for a in ps if a not in set(cr2ps.values())]
if len(_un)==1 and len(_mp)==1: cr2ps[_un[0]]=_mp[0]
pawn_ps={k:v[0] for k,v in ctrl.items()}; ps_pawn={}
for k,v in pawn_ps.items():
    if v in ps and S['spawn'].get(k,'') and S['spawn'][k].endswith('_PC_C'): ps_pawn.setdefault(v,k)
team={}
for c,data in S['cr'].items():
    for r in data.get('Rounds',{}).values():
        for rep in r.get('Reports',{}).values():
            for it in rep.get('Interactions',{}).values():
                if it.get('Subject') in sub2ps: team[sub2ps[it['Subject']]]=it.get('Team')
def code(a): return S['spawn'].get(ps_pawn.get(a),'?').replace('Default__','').replace('_PC_C','')
def agent(a): return NAMES.get(code(a),code(a))
LABEL={a:f"{agent(a)} ({'Azul' if team.get(a)=='Blue' else 'Vermelho'})" for a in ps}
ME=sub2ps.get(ME_PUUID)
by_guid={}
o=np.lexsort((M[:,0],M[:,1])); Ms=M[o]; g=Ms[:,1]; idx=np.flatnonzero(np.diff(g))+1
for s,e in zip(np.r_[0,idx],np.r_[idx,len(g)]): by_guid[int(g[s])]=Ms[s:e]
def state_at(a,t):
    arr=by_guid.get(ps_pawn.get(a))
    if arr is None: return None
    i=np.searchsorted(arr[:,0],t,side='right')-1
    return None if i<0 else arr[i]
def wrap(x): return (x+180)%360-180
def aim_err(a,b,t):
    A=state_at(a,t); B=state_at(b,t)
    if A is None or B is None: return None
    dx,dy,dz=B[2]-A[2],B[3]-A[3],B[4]-A[4]; dist=np.hypot(dx,dy)
    return wrap(A[5]-np.degrees(np.arctan2(dy,dx))), wrap(A[6])-np.degrees(np.arctan2(dz,dist)), dist, np.hypot(A[7],A[8])
kills=[];hits=[]
for (t,c,ri,fld,s,extra) in E['crev']:
    me=cr2ps.get(c)
    if me is None: continue
    o_=sub2ps.get(s)
    if fld=='DidKill': kills.append((t,me,o_,ri))
    elif fld in('firsthitdealt','firsthitrecv'): hits.append((t,me,o_,ri,fld))
ph=[(t,ex.get('NewPhase')) for t,ex in E['gs'] if 'NewPhase' in ex]
starts=[t for t,p in ph if p==4]; ends=[t for t,p in ph if p==5]
R=[(s,min([x for x in ends if x>s] or [1e12])) for s in starts]
def rnd(t):
    for i,(s,e) in enumerate(R):
        if s-35000<=t<=e+9000: return i
