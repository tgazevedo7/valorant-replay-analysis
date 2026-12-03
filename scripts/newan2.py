# Vida no inicio do duelo, recargas, economia (loadout) e crosshair
import os,sys,json,gzip,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import lib2
from lib2 import ps,pawn_ps,team,ME,kills,R,rnd,cr2ps
D=os.environ['DATA']
def gid(v): return v.get('net_guid') if isinstance(v,dict) else None
def short(p): return p.split('/')[-1].split('.')[0] if p else None
life=collections.defaultdict(list)   # pawn -> [(t,health,shield)]
cur={}
def upd(t,pw,changes):
    h,s=cur.get(pw,(None,None))
    for c in changes or []:
        n=(c.get('ChangedComponent') or {}).get('path')
        if n=='HealthDamageSection': h=c.get('LifeResult')
        elif n=='ShieldDamageSection': s=c.get('LifeResult')
    cur[pw]=(h,s); life[pw].append((t,h,s))
wown=collections.defaultdict(list); reloads=[]; magobj={}; mag=collections.defaultdict(list); xh={}
with gzip.open(f'{D}/extra.ndjson.gz','rb') as f:
    for line in f:
        h=line[:500]
        if b'MulticastNotifyDamage_' in h or b'MulticastNotifyHeal' in h or b'MulticastNotifyOverhealDecay' in h or b'MulticastSectionLifeChange' in h:
            o=json.loads(line); p=o['payload']; pw=gid(p.get('Character')) or o['actor_net_guid']
            upd(o['time_ms'],pw,p.get('LifeChangeEvents') or p.get('LifeChanges'))
        elif b'"ReloadState"' in line and b'EquippableStateMachineComponent' in h:
            o=json.loads(line); reloads.append((o['time_ms'],o['actor_net_guid']))
        elif b'AmmoComponent' in h:
            o=json.loads(line); ob=o['object_net_guid']
            if o.get('object_path'): magobj[ob]=o['object_path']
            p=o['payload'] or {}
            if 'AuthResourceAmount' in p and magobj.get(ob)=='MagazineAmmo': mag[o['actor_net_guid']].append((o['time_ms'],p['AuthResourceAmount']))
        elif b'"export_group_received"' in h[:40] and b'/Game/Equippables/Guns/' in h:
            o=json.loads(line); p=o['payload'] or {}
            if 'Owner' in p: wown[o['actor_net_guid']].append((o['time_ms'],gid(p['Owner'])))
        elif b'BombPlayerState' in h and b'CrosshairSettings' in line:
            o=json.loads(line); a=o['actor_net_guid']
            if a not in xh: xh[a]=o['payload']['CrosshairSettings']
def last(ser,t):
    v=None
    for x in ser:
        if x[0]<=t: v=x
        else: break
    return v
P=lambda pw: pawn_ps.get(pw)
# ---- vida no inicio do duelo (seus duelos) ----
md=json.load(open(f'{D}/mine_duels.json'))
duel=collections.Counter()
for d in md:
    pw=lib2.ps_pawn.get(ME); x=last(life.get(pw,[]),d['te']-50)
    hp=x[1] if x and x[1] is not None else 100
    k='full' if hp>=100 else 'hurt'
    duel[k]+=1; duel[k+'_won']+=1 if d['won'] else 0; duel[k+'_lost']+=1 if d['lost'] else 0
    op=lib2.ps_pawn.get(d['o']); y=last(life.get(op,[]),d['te']-50)
    ohp=y[1] if y and y[1] is not None else 100
    if hp<ohp: duel['less_hp']+=1; duel['less_hp_won']+=1 if d['won'] else 0; duel['less_hp_lost']+=1 if d['lost'] else 0
# ---- recargas ----
deaths=[(t,v) for t,k,v,ri in kills]
rl=collections.defaultdict(lambda: collections.Counter())
cap={a:max(x for t,x in s) for a,s in mag.items() if s}
for t,w in reloads:
    o=last(sorted(wown.get(w,[])),t)
    if not o: continue
    a=P(o[1]); ri=rnd(t)
    if a is None or ri is None or not (R[ri][0]<=t<=R[ri][1]): continue
    c=rl[a]; c['n']+=1
    m=last(mag.get(w,[]),t-30)
    if m and cap.get(w) and m[1]>=0.5*cap[w]: c['early']+=1
    if any(v==a and t<=tt<=t+3000 for tt,v in deaths): c['died']+=1
myrl=dict(rl[ME]); lob=collections.Counter()
for a,c in rl.items():
    if a!=ME: lob.update(c)
# ---- economia: gasto na fase de compra ----
money=collections.defaultdict(list)
with gzip.open(f'{D}/extra.ndjson.gz','rb') as f:
    for line in f:
        if b'MoneyManagementComponent' in line[:500]:
            o=json.loads(line); p=o['payload'] or {}
            if 'Money' in p: money[o['actor_net_guid']].append((o['time_ms'],p['Money']))
def spent(a,s0):
    ser=money.get(a,[]); w=[m for t,m in ser if s0-50000<=t<=s0]
    end=last(ser,s0+500)
    if not w or not end: return None
    return max(w)-end[1]
myteam=team.get(ME); eco=[]; ec=collections.Counter()
for i,(s0,e0) in enumerate(R):
    me_s=spent(ME,s0); tm=[spent(a,s0) for a in ps if team.get(a)==myteam and a!=ME]; tm=[x for x in tm if x is not None]
    ta=round(sum(tm)/len(tm)) if tm else None
    eco.append(dict(r=i,me=me_s,team=ta))
    if me_s is None or ta is None or i in (0,12): continue
    ec['n']+=1; ec['me_spent']+=me_s; ec['team_spent']+=ta
    if me_s<700 and ta>=2500: ec['salvou_sozinho']+=1
    if me_s>=2500 and ta<1000: ec['forcou_sozinho']+=1
out=dict(duel=dict(duel),reload_me=myrl,reload_lobby=dict(lob),eco=eco,eco_sum=dict(ec),xhair=xh.get(ME))
json.dump(out,open(f'{D}/extra_an2.json','w'),ensure_ascii=False,indent=1)
print(D[-8:],dict(duel),myrl,dict(lob),dict(ec))
