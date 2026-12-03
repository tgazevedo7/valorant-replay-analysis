import re,numpy as np,collections
from lib2 import *
RX=re.compile(r'^Default__(GameObject|Zone|Pawn|Actor|AIPawn)_([A-Za-z]+)_([A-Z0-9])_(.+?)_C$')
PX=re.compile(r'^Default__Projectile_([A-Za-z]+)_([A-Z0-9])_')
SKIP=('SmokeManager','ResTarget','Heal_AOE','SpeedStim','SecondWire','ForceModuleProxy','ForceProxyManager','MapMissileMarker','TrajectoryWarning','RewindTarget','SonarPing','SegmentManager','Drone_Abilities')
def kind(n,cd):
    if any(s in n for s in SKIP): return None
    if n=='Wall_Fortifying': return None
    l=n.lower()
    if 'smoke' in l or n=='Cage': return 'smoke'
    if 'wall_segment' in l or n=='Tunnel': return 'wall'
    if any(k in l for k in ('flamewall','hawkflash','sonicwave','waveform','beeswarm','orbitalstrike','bomb','explosion','sphere','fissure','fusionblast','shockwave','mortar','shellshock','pullarea','levitate','net','beam','segment','molly','fire','acid','snake','incend')): return 'area'
    if any(k in l for k in ('camera','trip','trap','tether','sonarbolt','drone','hound','spider','dart','sensor','turret','alarm','hat','pullblast')): return 'device'
    return 'device'
TIPO=[('Smoke','smoke'),('Cage','jaula'),('Wall_Segment','parede'),('Tunnel','parede'),('FlameWall','parede de fogo'),('Fissure','concussão'),('Shockwave','ult'),('FusionBlast','concussão'),
 ('ElectricSphere','concussão'),('ShellShock','concussão'),('PullArea','puxão'),('Levitate','ult'),('WaveForm','ult'),('SonicWave','ult'),('Beam','ult'),('HawkFlash','flash'),
 ('ExplosiveBolt','dano'),('Mortar','míssil'),('Segment','ult'),('Explosion','dano'),('BeeSwarm','nanoswarm'),('Bomb','ult'),('OrbitalStrike','ult'),('TimeSlow','lentidão'),('Net','rede'),
 ('PossessableCamera','câmera'),('Camera','câmera'),('TripWire','trip'),('CageTrap','jaula'),('Tether','teleporte'),('Trap','armadilha'),('SonarBolt','flecha recon'),('RevealDart','dardo'),
 ('Drone','drone'),('WolfHound','cão'),('Scout','cão'),('Spider','drone'),('Dart','dardo'),('Turret','torreta'),('Alarm','alarme'),('LoSReveal','assombração'),('Pack','ult'),('Hat','ult'),
 ('PullBlast','dash'),('Boomba','robô'),('Pit','ult')]
def tipo(n):
    for k,v in TIPO:
        if k.lower() in n.lower(): return v
    return 'skill'
OVR={('Wraith','4'):'Ability2',('Wraith','E'):'Grenade',('Phoenix','Q'):'Grenade',('Thorne','E'):'Grenade',('Thorne','4'):'Ability1',('Thorne','Q'):'Ability2',
 ('Hunter','Q'):'Ability2',('Hunter','4'):'Ability1',('Hunter','E'):'Grenade',('Sarge','4'):'Ability2',('Sarge','E'):'Grenade',('Clay','E'):'Grenade',('Cable','4'):'Ability2'}
def apislot(cd,slot,name):
    if cd=='Deadeye': return 'Grenade' if 'Trap' in name else 'Ability2'
    return OVR.get((cd,slot)) or {'Q':'Ability1','E':'Ability2','4':'Grenade','C':'Grenade','X':'Ultimate'}.get(slot,'Ability1')
FLASHKIND={'hush':('Paprika','Ability1'),'phoenix':('Phoenix','Ability2'),'skye':('Guide','Ability2'),'breach':('Breach','Ability1'),'kayo':('Grenadier','Ability1'),'grenadier':('Grenadier','Ability1')}
def build(idx,t_start,t_end):
    import os,json as _j
    INST={}
    if os.path.exists(f'{D}/abil_all.json'):
        INST={o['a']:o['inst'] for o in _j.load(open(f'{D}/abil_all.json'))['abil'] if o.get('inst')}
    closes={}
    for t,a in E['closes']: closes.setdefault(a,t)
    bycode=collections.defaultdict(list)
    for p in idx: bycode[code(p)].append(p)
    proj=collections.defaultdict(list)
    for t,a,arch,loc in E['spawns']:
        m=PX.match(arch or '')
        if m and loc: proj[(m.group(1),m.group(2))].append((t,loc))
    out=[]
    for t,a,arch,loc in E['spawns']:
        m=RX.match(arch or '')
        if m: cd,slot,name=m.group(2),m.group(3),m.group(4)
        else:
            m2=re.match(r'^Default__(GameObject|Zone)_(Smonk)_(NewSmoke(?:_PDS)?)_C$',arch or '')
            if not m2: continue
            cd,slot,name=m2.group(2),'E','Smoke_'+m2.group(3)
        if not loc or not (t_start<=t<=t_end): continue
        if (abs(loc['x'])+abs(loc['y']))<1: continue
        cands=bycode.get(cd)
        if not cands: continue
        owner=cands[0]
        ip=pawn_ps.get(INST.get(a)) if a in INST else None
        if ip in idx: owner=ip
        elif len(cands)>1:
            pr=[x for x in proj.get((cd,slot),[]) if t-4000<=x[0]<=t]
            ref=(pr[-1][1],pr[-1][0]) if pr else (loc,t)
            def dist(p):
                st=state_at(p,ref[1]); return 1e12 if st is None else np.hypot(st[2]-ref[0]['x'],st[3]-ref[0]['y'])
            owner=min(cands,key=dist)
        k=kind(name,cd)
        if k is None: continue
        t1=closes.get(a); life=min(max((t1 or t+3000)-t,500),110000 if k=='device' else 25000)
        out.append([int(t),int(life),idx[owner],{'4':'C'}.get(slot,slot),k,round(loc['x']),round(loc['y']),NAMES.get(cd,cd),tipo(name),cd+'_'+apislot(cd,slot,name)])
    return out

def flashes(idx,t_start,t_end):
    by=collections.defaultdict(dict); hits=collections.defaultdict(list)
    for f in E['flash']:
        g=f.get('flash_actor_net_guid'); ty=f['type']
        if ty=='valorant_flash_cast': by[g]['cast']=f
        elif ty=='valorant_flash_exploded': by[g]['pop']=f
        elif ty=='valorant_flash_player_hit': hits[g].append(f)
    out=[]
    for g,d in by.items():
        c=d.get('cast'); p=d.get('pop')
        if not c or not p or not (t_start<=c['time_ms']<=t_end): continue
        o=sub2ps.get(c.get('caster_subject'))
        if o not in idx: continue
        cx,cy=c['location']['x'],c['location']['y']; px,py=p['location']['x'],p['location']['y']
        if np.hypot(px*100-cx,py*100-cy)<np.hypot(px-cx,py-cy): px,py=px*100,py*100
        hs=[[idx[sub2ps[h['target_subject']]],round(h.get('initial_duration_seconds') or 0,2)] for h in hits[g] if sub2ps.get(h.get('target_subject')) in idx]
        fk=FLASHKIND.get((c.get('flash_kind') or '').split('_')[0]); ic=(fk[0]+'_'+fk[1]) if fk else code(o)+'_Ability1'
        out.append([int(c['time_ms']),int(p['time_ms']),idx[o],round(cx),round(cy),round(px),round(py),agent(o),hs,ic])
    return sorted(out)
