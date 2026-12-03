import sys,os,json,pickle,collections,re,numpy as np
EXP,OUT=sys.argv[1],sys.argv[2]; os.makedirs(OUT,exist_ok=True)
ev=os.path.join(EXP,'events.ndjson'); mv=os.path.join(EXP,'movement.ndjson')
def merge(dst,src):
    for k,v in src.items():
        if v is None: continue
        if isinstance(v,dict) and 'Updates' in v:
            lst=dst.setdefault(k,{})
            for i,u in enumerate(v['Updates']):
                idx=u.get('Index') if u.get('Index') is not None else i
                merge(lst.setdefault(idx,{}),u)
        else: dst[k]=v
spawn={}; ps=collections.defaultdict(dict); rounds={}; cr=collections.defaultdict(dict)
crev=[]; seen=collections.defaultdict(dict); poss=[]; gs=[]; spawns=[]; closes=[]; oepi=collections.defaultdict(dict); flash=[]
oe={}; ctrl={}; pawnowner={}; shots=[]; site={}
for l in open(ev):
    if l.startswith('{"type":"actor_spawned"'):
        d=json.loads(l); spawn[d['actor_net_guid']]=d.get('archetype_path'); spawns.append((d['time_ms'],d['actor_net_guid'],d.get('archetype_path'),d.get('location'))); continue
    if l.startswith('{"type":"actor_closed"'):
        d=json.loads(l); closes.append((d['time_ms'],d['actor_net_guid'])); continue
    if l.startswith('{"type":"valorant_shot_received"'):
        d=json.loads(l); s=d['shot']; fp=s.get('firing_player_state'); eq=s.get('equippable') or {}
        shots.append((d['time_ms'],fp.get('net_guid') if isinstance(fp,dict) else None,eq.get('name') if isinstance(eq,dict) else None)); continue
    if '"type":"valorant_flash' in l or '"type":"valorant_nearsight' in l:
        flash.append(json.loads(l)); continue
    if '"payload":{' not in l: continue
    d=None
    if 'BombPlayerState_C"' in l:
        d=json.loads(l); p=d['payload']
        for k in ('Subject','PossessedCharacter','SpawnedCharacter','CompetitiveTier','PlayerId'):
            if p.get(k) is not None: ps[d['actor_net_guid']][k]=p[k]
        if 'PossessedCharacter' in p or 'SpawnedCharacter' in p:
            poss.append((d['time_ms'],d['actor_net_guid'],(p.get('PossessedCharacter') or {}).get('net_guid'),(p.get('SpawnedCharacter') or {}).get('net_guid')))
        continue
    if 'BombGameState_C"' in l:
        d=json.loads(l); p=d.get('payload') or {}
        if 'RoundResults' in p:
            for u in p['RoundResults']['Updates']:
                if u.get('RoundNumber') is not None: rounds[u['RoundNumber']]=u
        extra={k:v for k,v in p.items() if k not in ('DisplayRemainingTime','GamePhaseElapsedTime','StateRemainingTime','ReplicatedWorldTimeSecondsDouble')}
        if extra: gs.append((d['time_ms'],extra))
        continue
    if 'Bomb_CombatReportComponent_C"' in l:
        d=json.loads(l); c=d['actor_net_guid']; t=d['time_ms']; merge(cr[c],d['payload'])
        for ri,r in cr[c].get('Rounds',{}).items():
            for pi,rep in r.get('Reports',{}).items():
                key=(ri,pi)
                if rep.get('Died') and not seen[c].get((key,'died')):
                    seen[c][(key,'died')]=1; crev.append((t,c,ri,'died',None,rep.get('DeathLocation')))
                for ii,it in rep.get('Interactions',{}).items():
                    s=it.get('Subject')
                    for fld in ('DidKill','WasKiller'):
                        if it.get(fld) and not seen[c].get((key,ii,fld)):
                            seen[c][(key,ii,fld)]=1; crev.append((t,c,ri,fld,s,None))
                    if (it.get('HitsDealt') or 0)>0 and not seen[c].get((key,ii,'hd')):
                        seen[c][(key,ii,'hd')]=1; crev.append((t,c,ri,'firsthitdealt',s,None))
                    if (it.get('HitsReceived') or 0)>0 and not seen[c].get((key,ii,'hr')):
                        seen[c][(key,ii,'hr')]=1; crev.append((t,c,ri,'firsthitrecv',s,None))
        continue
    if 'OwnerExclusivePlayerInfo"' in l:
        d=json.loads(l); p=d['payload']
        if p.get('Owner'): oe[d['actor_net_guid']]=p['Owner']['net_guid']
        for u in p.get('RoundInfos') or []:
            oepi[d['actor_net_guid']][u.get('RoundNumber',u.get('Index'))]=u
        continue
    if 'PlantedAtSite' in l:
        d=json.loads(l); site[d['actor_net_guid']]=d['payload']['PlantedAtSite']; continue
    if '_PC_C"' in l:
        d=json.loads(l); p=d.get('payload') or {}; a=d['actor_net_guid']
        if p.get('PlayerState'): ctrl.setdefault(a,p['PlayerState']['net_guid'])
        if p.get('Owner'): pawnowner.setdefault(a,p['Owner']['net_guid'])
cr2ps={}
ctrl2ps={pawnowner[a]:ctrl[a] for a in ctrl if a in pawnowner}
for c,o in oe.items():
    if o in ctrl2ps: cr2ps[c]=ctrl2ps[o]
pickle.dump(dict(spawn=spawn,ps=dict(ps),rounds=rounds,cr=dict(cr)),open(f'{OUT}/summ.pkl','wb'))
pickle.dump(dict(cr=dict(cr),crev=crev,poss=poss,gs=gs,spawns=spawns,closes=closes,oepi=dict(oepi),flash=flash,site=site),open(f'{OUT}/ev.pkl','wb'))
pickle.dump(({},{a:(v,'_PC_C') for a,v in ctrl.items()}),open(f'{OUT}/oe.pkl','wb'))
pickle.dump(cr2ps,open(f'{OUT}/cr2ps.pkl','wb'))
json.dump([[t,p,None,None,json.dumps({'name':w})] for t,p,w in shots],open(f'{OUT}/shots.json','w'))
rx=re.compile(r'"time_ms":(\d+).*?"shooter_character_net_guid":(\d+).*?"position":\{"x":([-\d.eE]+),"y":([-\d.eE]+),"z":([-\d.eE]+)\},"yaw":([-\d.eE]+),"pitch":([-\d.eE]+),"velocity":\{"x":([-\d.eE]+),"y":([-\d.eE]+),"z":([-\d.eE]+)\}.*?"movement_state":(\d+)')
rows=[tuple(float(x) for x in m.groups()) for m in (rx.search(l) for l in open(mv)) if m]
np.save(f'{OUT}/mov.npy',np.array(rows))
m=json.load(open(os.path.join(EXP,'manifest.json'))); json.dump({k:m.get(k) for k in ('replay_build','duration_ms','parse_status')},open(f'{OUT}/meta.json','w'))
print('ps',len(ps),'rounds',len(rounds),'cr',len(cr),'cr2ps',len(cr2ps),'shots',len(shots),'mov',len(rows))
