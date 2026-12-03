import sys,json
EXP,OUT=sys.argv[1],sys.argv[2]
blinds={}; inst={}; qspawn={}
for l in open(f'{EXP}/events.ndjson'):
    if l.startswith('{"type":"actor_spawned"') and 'Paprika_Q_RedirectFlash' in l:
        d=json.loads(l); qspawn[d['actor_net_guid']]=(d['time_ms'],d.get('archetype_path'))
    elif 'BlindManagerComponent"' in l and 'ActiveBlinds' in l:
        d=json.loads(l)
        for b in d['payload']['ActiveBlinds'] or []:
            if not b or not b.get('BlindConfig'): continue
            key=(d['actor_net_guid'],b.get('BlindId'),b.get('EffectId'))
            if key not in blinds: blinds[key]=dict(t=d['time_ms'],victim=d['actor_net_guid'],cfg=(b['BlindConfig'].get('path') or '').split('.')[-1],dur=b.get('InitialDuration') or 0,cause=(b.get('CausingActor') or {}).get('net_guid'))
    elif 'Paprika_Q_RedirectFlash' in l and '"Instigator"' in l and '"export_group_received"' in l:
        d=json.loads(l); i=(d.get('payload') or {}).get('Instigator')
        if i: inst[d['actor_net_guid']]=i['net_guid']
json.dump(dict(blinds=list(blinds.values()),inst=inst,qspawn=qspawn),open(f'{OUT}/blinds.json','w'))
print(OUT[-8:],'blinds',len(blinds),'qproj',len(qspawn),'with inst',len(inst))
