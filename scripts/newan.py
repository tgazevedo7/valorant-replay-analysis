# Analises novas a partir de extra.ndjson.gz (DATA=dir da partida)
import os, sys, json, gzip, collections, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import lib2
from lib2 import ps, pawn_ps, ps_pawn, team, agent, ME, kills, R, rnd, state_at, sub2ps
D=os.environ['DATA']
def short(p):
    if not p: return None
    return p.split('/')[-1].split('.')[0]
def g(d,k):
    if not isinstance(d,dict): return None
    v=d.get(k)
    return v.get('net_guid') if isinstance(v,dict) else None
abil_all=json.load(open(f'{D}/abil_all.json'))['abil'] if os.path.exists(f'{D}/abil_all.json') else []
INST={o['a']:o.get('inst') for o in abil_all}
NAME={o['a']:o.get('name') for o in abil_all}
force=[]; eff=[]; dmg=[]; foot=[]; bomb=[]; money=[]; purch=[]; wown={}; charges=collections.defaultdict(list); sigs=collections.defaultdict(list)
abil_actor={}; casts=[]; bps=collections.defaultdict(list); tiers={}; xhair={}; pings=collections.defaultdict(list); orbs=set(); endr=[]; gunreq=[]; states=[]
WEAP=re.compile(r'/Game/Equippables/(Guns|Melee)/')
with gzip.open(f'{D}/extra.ndjson.gz','rb') as f:
    for line in f:
        h=line[:500]
        if b'NetMulticastApplyForceModule' in h:
            o=json.loads(line); p=o['payload']
            force.append((o['time_ms'], g(p,'Character'), short((p.get('Module') or {}).get('path')), g(p,'Source'), p.get('Duration')))
        elif b'MulticastPlayContinuousEffect' in h or b'MulticastPlayOneShotEffect' in h:
            o=json.loads(line); p=o['payload']; n=short((p.get('EffectContainer') or {}).get('path'))
            ctx=None
            for fo in p.get('FunctionObjectValues') or []:
                if (fo.get('Name') or {}).get('TagName')=='FXC.EffectContext': ctx=(fo.get('Value') or {}).get('net_guid')
            eff.append((o['time_ms'], o['actor_net_guid'], n, ctx, g(p,'ClientControllerThatTriggered')))
        elif b'MulticastNotifyDamage_' in h:
            o=json.loads(line); p=o['payload']
            ass=[((a.get('AssistTag') or {}).get('TagName'), g(a,'Assister'), short((a.get('AssistingEquippableClass') or {}).get('path'))) for a in p.get('AssistsList') or []]
            life=None
            for lc in p.get('LifeChangeEvents') or []:
                pass
            dmg.append(dict(t=o['time_ms'], k='P' if b'Damage_Point' in h else 'B', v=g(p,'Character'), aps=g(p,'DamagerPlayerState'), apawn=g(p,'EventInstigatorPawn'),
                icon=short((p.get('DamageIcon') or {}).get('path')), dealt=p.get('DamageDealt'), taken=p.get('DamageTaken'), reg=p.get('RegionalDamage'),
                wall=p.get('IsWallPenetration'), zoom=p.get('EquippableUsedZoomed'), killed=p.get('DamageKilledTarget'), alive=p.get('AliveAfterDamage'),
                comp=(p.get('DamagedComponent') or {}).get('path'), ass=ass, kc=g(p,'KillCreditPlayerState')))
        elif b'valorant_footstep_received' in h[:60]:
            o=json.loads(line); L=o.get('location') or {}
            foot.append((o['time_ms'], sub2ps.get(o.get('subject')), L.get('x'), L.get('y'), L.get('z')))
        elif b'Comp_BombEvents_C:' in h:
            o=json.loads(line); bomb.append((o['time_ms'], o['function_name'], o['payload']))
        elif b'MoneyManagementComponent' in h:
            o=json.loads(line); p=o['payload']; money.append((o['time_ms'], o['actor_net_guid'], p.get('Money'), p.get('StartOfRoundMoney')))
        elif b'PurchasedItemComponent' in h:
            o=json.loads(line); p=o['payload']; purch.append((o['time_ms'], o['actor_net_guid'], short((p.get('Purchaseable') or {}).get('path')), g(p,'PurchasingPlayerState'), p.get('PurchasableTransactionSource'), p.get('IsCurrentSessionPurchase')))
        elif b'"export_group_received"' in h[:40] and WEAP.search(h.decode('utf-8','replace')):
            o=json.loads(line); p=o['payload'] or {}
            if 'Owner' in p: wown.setdefault(o['actor_net_guid'],[]).append((o['time_ms'], g(p,'Owner')))
        elif b'EquipmentChargeComponent' in h:
            o=json.loads(line); p=o['payload']
            if 'AuthResourceAmount' in p: charges[o['actor_net_guid']].append((o['time_ms'], p['AuthResourceAmount']))
        elif b'SignatureAbilityResourceComponent' in h:
            o=json.loads(line); p=o['payload']
            if 'AuthResourceAmount' in p: sigs[o['actor_net_guid']].append((o['time_ms'], p['AuthResourceAmount']))
        elif b'BombPlayerState.BombPlayerState_C' in h:
            o=json.loads(line); p=o['payload']; a=o['actor_net_guid']
            if 'NumUltimatePoints' in p: bps[a].append((o['time_ms'], p['NumUltimatePoints']))
            if 'CompetitiveTier' in p: tiers[a]=p['CompetitiveTier']
            if 'CrosshairSettings' in p and a not in xhair: xhair[a]=p['CrosshairSettings']
            if 'Ping' in p: pings[a].append(p['Ping'])
        elif b'OrbPickedUpRPC' in h:
            o=json.loads(line); p=o['payload']; orbs.add((o['time_ms'], g(p,'OrbGatherer'), g(p,'CollectableOrb')))
        elif b'MulticastEndRound' in h:
            o=json.loads(line); endr.append((o['time_ms'], o['payload']))
        elif b'GunRequestComponent:' in h:
            o=json.loads(line); p=o['payload']; gunreq.append((o['time_ms'], o['function_name'], o['actor_net_guid'], short((p.get('RequestedGun') or {}).get('path')), g(p,'FulfillingPlayer')))
        elif b'"export_group_received"' in h[:40] and b'/Abilities/' not in h and re.search(rb'\.Ability_[A-Za-z]+_[A-Z0-9]_', h):
            o=json.loads(line); p=o['payload'] or {}; a=o['actor_net_guid']
            m=re.search(r'\.Ability_([A-Za-z]+)_([A-Z0-9])_([A-Za-z0-9_]+)_C', o['export_group_path'])
            if m and 'CreatedByCharacter' in p: abil_actor[a]=(g(p,'CreatedByCharacter'), m.group(1), m.group(2), m.group(3))
            if m and g(p,'Projectile'): casts.append((o['time_ms'], a, m.group(1), m.group(2)))
            if m and g(p,'SpawnedBlast'): casts.append((o['time_ms'], a, m.group(1), m.group(2)))
pawns_of=collections.defaultdict(set)
for pw,pp in pawn_ps.items(): pawns_of[pp].add(pw)
def P(pw): return pawn_ps.get(pw)
def LAB(a): return lib2.LABEL.get(a, agent(a))+('*' if a==ME else '')
def enemy(a,b): return a is not None and b is not None and team.get(a)!=team.get(b)
mypawns=pawns_of[ME]
nr=len(R)
deaths=[(t,k,v,ri) for t,k,v,ri in kills]
def died_within(v,t,win=3000):
    for tk,k,vv,ri in deaths:
        if vv==v and t<=tk<=t+win: return (tk,k)
    return None
# ---------- A. habilidades confirmadas (Hush = Paprika) ----------
hush_players=[a for a in ps if lib2.code(a)=='Paprika']
abilA={}
for hp in hush_players:
    hpw=pawns_of[hp]
    # puxao: ForceModule ContinuousPull agrupado por Source
    pulls=collections.defaultdict(set); tpull={}
    for t,ch,mod,src,dur in force:
        if mod=='ForceModule_Paprika_E_RedirectPull_ContinuousPull':
            caster=P(INST.get(src)) if INST.get(src) else None
            if caster is None:
                # fallback: unico Hush do outro time da vitima
                cands=[x for x in hush_players if enemy(x,P(ch))] or hush_players
                caster=cands[0] if len(cands)==1 else None
            if caster==hp:
                pulls[src].add(ch); tpull.setdefault(src,t)
    ecasts=[c for c in casts if c[2]=='Paprika' and c[3]=='E' and abil_actor.get(c[1],(None,))[0] in hpw]
    qcasts=[c for c in casts if c[2]=='Paprika' and c[3]=='Q' and abil_actor.get(c[1],(None,))[0] in hpw]
    dashes=[x for x in force if x[2]=='ForceModule_Paprika_4_PullDash' and x[1] in hpw]
    pull_list=[]
    for src,chs in pulls.items():
        t=tpull[src]; en=[P(c) for c in chs if enemy(hp,P(c))]; al=[P(c) for c in chs if P(c) is not None and not enemy(hp,P(c))]
        fu=[(v,died_within(v,t,4000)) for v in en]
        pull_list.append(dict(t=t, r=rnd(t), enemies=[agent(v) for v in en], allies=[agent(v) for v in al], died=[agent(v) for v,d in fu if d], my_kill=sum(1 for v,d in fu if d and d[1]==hp)))
    conc=[(t,P(a)) for t,a,n,ctx,cc in eff if n=='FXC_Global_ConcussedWavy_Prototype' and ctx in hpw]
    conc_list=[dict(t=t, r=rnd(t), target=agent(v), enemy=enemy(hp,v), died=bool(died_within(v,t,4000))) for t,v in conc]
    # ult: ForceModule Levitate_DOME e efeito LevitationVictim
    ults=[o for o in abil_all if o.get('code')=='Paprika' and 'LevitateZone' in (o.get('name') or '') and P(o.get('inst')) == hp]
    lev=collections.defaultdict(set)
    for t,ch,mod,src,dur in force:
        if mod and 'Paprika_Levitate' in mod:
            if P(INST.get(src))==hp or (INST.get(src) is None and enemy(hp,P(ch))): lev[(src)].add((t,ch))
    victims_fx=[(t,P(a)) for t,a,n,ctx,cc in eff if n in ('FXC_Paprika_X_LevitationVictim',)]
    ult_list=[]
    for o in ults:
        t0=o['t']; inwin=set()
        for (src),s in lev.items():
            for t,ch in s:
                if t0-1000<=t<=t0+6000: inwin.add(P(ch))
        for t,v in victims_fx:
            if t0-1000<=t<=t0+6000 and v is not None: inwin.add(v)
        en=[v for v in inwin if enemy(hp,v)]
        ult_list.append(dict(t=t0, r=rnd(t0), enemies=[agent(v) for v in en], allies=[agent(v) for v in inwin if v not in en], died=[agent(v) for v in en if died_within(v,t0,8000)]))
    abilA[LAB(hp)]=dict(me=hp==ME, E_casts=len(ecasts), Q_casts=len(qcasts), C_dashes=len(dashes), X_uses=len(ults), pulls=sorted(pull_list,key=lambda x:x['t']), concs=conc_list, ults=ult_list)
# concussoes e "controle" causados por todos (lobby)
ccall=collections.Counter()
for t,a,n,ctx,cc in eff:
    if n=='FXC_Global_ConcussedWavy_Prototype' and P(ctx) is not None and enemy(P(ctx),P(a)): ccall[P(ctx)]+=1
# ---------- B. dano e regiao ----------
GUNS=set()
st=collections.defaultdict(lambda: dict(head=0,body=0,leg=0,dmg=0,wall=0,hits=0,kills=0,hskills=0,recv=0, zoomhits=0))
perweap=collections.defaultdict(lambda: dict(head=0,body=0,leg=0))
for d in dmg:
    v=P(d['v']); a=d['aps']
    if v is None or a is None or not enemy(a,v): continue
    s=st[a]; s['dmg']+=d['taken'] or 0; st[v]['recv']+=d['taken'] or 0
    if d['k']=='P' and d['comp']=='CharacterMesh0' or (d['k']=='P' and d['comp']=='HitBoxCapsule'):
        r=d['reg'] or ''
        key='head' if 'head' in r else 'leg' if 'leg' in r else 'body' if 'normal' in r else None
        if key:
            s[key]+=1; s['hits']+=1; perweap[(a,d['icon'])][key]+=1
            if d['zoom']: s['zoomhits']+=1
        if d['wall']: s['wall']+=1
    if d['killed']:
        s['kills']+=1
        if d['k']=='P' and 'head' in (d['reg'] or ''): s['hskills']+=1
gun={}
for a in ps:
    s=st[a]; n=s['head']+s['body']+s['leg']
    gun[LAB(a)]=dict(me=a==ME, team=team.get(a), hs=round(100*s['head']/n,1) if n else None, bs=round(100*s['body']/n,1) if n else None, ls=round(100*s['leg']/n,1) if n else None,
        hits=n, adr=round(s['dmg']/max(nr,1),1), wall=s['wall'], hskill=round(100*s['hskills']/s['kills'],0) if s['kills'] else None, zoom=round(100*s['zoomhits']/n,0) if n else None, recv=round(s['recv']/max(nr,1),1))
myweap={k[1]:v for k,v in perweap.items() if k[0]==ME}
# ---------- C. assistencias (como o jogo conta) ----------
asst=collections.defaultdict(collections.Counter)
for d in dmg:
    if d['killed'] or d['alive'] is False:
        seen=set()
        for tag,who,cls in d['ass']:
            if who is None or (who,tag) in seen: continue
            seen.add((who,tag)); asst[LAB(who)][tag]+=1
# ---------- D. passos ----------
LIM=3000
fs=collections.defaultdict(lambda:[0,0])
for t,a,x,y,z in foot:
    if a is None or x is None: continue
    near=False
    for b in ps:
        if not enemy(a,b): continue
        s=state_at(b,t)
        if s is None or t-s[0]>500: continue
        if (s[2]-x)**2+(s[3]-y)**2<LIM*LIM:
            # inimigo vivo? (morto nao escuta)
            dd=[tk for tk,k,v,ri in deaths if v==b and tk<=t and rnd(tk)==rnd(t)]
            if not dd: near=True; break
    fs[a][0]+=1; fs[a][1]+=near
steps={LAB(a):dict(me=a==ME, per_round=round(fs[a][0]/max(nr,1),1), near_enemy_per_round=round(fs[a][1]/max(nr,1),1)) for a in ps}
# ---------- E. utilitaria nao usada na morte + ult ----------
def last_before(series,t):
    v=None
    for tt,x in series:
        if tt<=t: v=x
        else: break
    return v
cost={}
for a,ser in bps.items():
    c=lib2.code(a) if a in ps else None
    if c: cost[c]=max(cost.get(c,0), max(x for t,x in ser))
unused=collections.defaultdict(lambda: collections.Counter()); ndeaths=collections.Counter(); ult_ready_death=collections.Counter()
for t,k,v,ri in deaths:
    ndeaths[v]+=1
    rs=R[ri][0] if ri is not None and ri<len(R) else None
    for act,(pw,cd,slot,nm) in abil_actor.items():
        if P(pw)!=v: continue
        ser=sorted(charges.get(act,[])+sigs.get(act,[]))
        x=last_before(ser,t)
        if x: unused[v][slot]+=x
    ser=bps.get(v,[])
    up=last_before(ser,t)
    c=lib2.code(v)
    if up is not None and cost.get(c) and up>=cost[c]: ult_ready_death[v]+=1
util={LAB(a):dict(me=a==ME, deaths=ndeaths[a], unused_per_death=round(sum(unused[a].values())/max(ndeaths[a],1),2), by_slot=dict(unused[a]), ult_ready_deaths=ult_ready_death[a]) for a in ps}
# ult: rodadas com ult pronta no inicio e usos
ultinfo={}
for a in ps:
    c=lib2.code(a); ser=bps.get(a,[]); full=0
    for s,e in R:
        x=last_before(ser,s)
        if x is not None and cost.get(c) and x>=cost[c]: full+=1
    ultinfo[LAB(a)]=dict(cost=cost.get(c), rounds_full_at_start=full, orbs=sum(1 for t,gp,o in orbs if P(gp)==a))
# ---------- F. economia ----------
eco=[]
mt=sorted([m for m in money if m[1]==ME])
for i,(s,e) in enumerate(R):
    start=last_before([(t,m) for t,a,m,so in mt if so is not None],s+1) 
    before=last_before([(t,m) for t,a,m,so in mt],s-30000)
    after=last_before([(t,m) for t,a,m,so in mt],s+500)
    eco.append(dict(r=i, money_after_buy=after))
drops_given=collections.Counter(); drops_recv=collections.Counter()
for t,it,pur,buyer,src,cur in purch:
    if src!='purchase' and src!='Purchase': pass
    own=wown.get(it)
    if not own or buyer is None: continue
    first=[P(o) for tt,o in sorted(own) if o and P(o) is not None]
    if first and first[0]!=buyer and not enemy(first[0],buyer):
        drops_given[buyer]+=1; drops_recv[first[0]]+=1
econ={LAB(a):dict(me=a==ME, drops_given=drops_given[a], drops_recv=drops_recv[a]) for a in ps}
# ---------- G. spike ----------
spike=[]
for t,fn,p in bomb:
    if fn in ('BombPlantedRPC','BombDefusedRPC','BombPlantStartRPC','BombPlantCancelRPC','BombDefuseStartRPC','BombDefuseStopRPC','BombExplodedRPC'):
        who=g(p,'BombPlanter') or g(p,'Planter') or g(p,'DefusingCharacter') or g(p,'Defuser')
        spike.append(dict(t=t, r=rnd(t), ev=fn.replace('RPC','').replace('Bomb',''), who=agent(P(who)) if P(who) else None, me=P(who)==ME, site=(p or {}).get('PlantSite')))
# ---------- H. lobby ----------
lobby={LAB(a):dict(me=a==ME, team=team.get(a), tier=tiers.get(a), ping=int(np.median(pings[a])) if pings.get(a) else None) for a in ps}

# detalhe por morte (eu) + uso de ult de todos
SLOTK={'Q':'Q','E':'E','4':'C','C':'C'}
def death_detail(v,t):
    d={'Q':0,'E':0,'C':0}
    for act,(pw,cd,slot,nm) in abil_actor.items():
        if P(pw)!=v: continue
        x=last_before(sorted(charges.get(act,[])+sigs.get(act,[])),t) or 0
        k=SLOTK.get(slot)
        if k: d[k]+=x
    up=last_before(bps.get(v,[]),t); c=lib2.code(v)
    d['ult']=bool(up is not None and cost.get(c) and up>=cost[c])
    return d
mydeaths=[]; anyun=collections.Counter()
for t,k,v,ri in deaths:
    d=death_detail(v,t)
    if d['Q']+d['E']+d['C']>0: anyun[v]+=1
    if v==ME: d['r']=ri; d['t']=t; mydeaths.append(d)
for a in ps: util[LAB(a)]['any_unused_pct']=round(100*anyun[a]/ndeaths[a]) if ndeaths[a] else None
half=R[12][0] if len(R)>12 else None
for a in ps:
    c=lib2.code(a); ser=bps.get(a,[]); n=0
    for (t0,x0),(t1,x1) in zip(ser,ser[1:]):
        if cost.get(c) and x0>=cost[c] and x1<x0 and not (half and abs(t1-half)<40000): n+=1
    ultinfo[LAB(a)]['uses']=n
out=dict(rounds=nr, mydeaths=mydeaths, abilities=abilA, concuss_by={LAB(a):n for a,n in ccall.items()}, gun=gun, myweap=myweap, assists={k:dict(v) for k,v in asst.items()}, steps=steps, step_limit=LIM, util=util, ult=ultinfo, econ=econ, spike=spike, lobby=lobby, my_xhair=xhair.get(ME), endround=[(t,p) for t,p in endr], gunreq=len(gunreq))
json.dump(out, open(f'{D}/extra_an.json','w'), ensure_ascii=False, indent=1, default=str)
print('ok', D[-8:], 'dmg',len(dmg),'force',len(force),'eff',len(eff),'foot',len(foot),'abil_actor',len(abil_actor),'casts',len(casts))
