import sys,json,re,collections
EXP,OUT=sys.argv[1],sys.argv[2]
spawn={}; close={}; inst={}; blinds={}
rx=re.compile(r'^Default__(?:GameObject|Zone|Pawn|Actor|AIPawn)_([A-Za-z]+)_(?:([A-Z0-9])_)?(.+?)_C$')
for l in open(f'{EXP}/events.ndjson'):
    if l.startswith('{"type":"actor_spawned"'):
        d=json.loads(l); a=d.get('archetype_path') or ''
        if rx.match(a) and d.get('location'): spawn[d['actor_net_guid']]=(d['time_ms'],a,d['location'])
    elif l.startswith('{"type":"actor_closed"'):
        d=json.loads(l); close.setdefault(d['actor_net_guid'],d['time_ms'])
    elif '"Instigator"' in l and '"export_group_received"' in l:
        d=json.loads(l); i=(d.get('payload') or {}).get('Instigator')
        if i and d['actor_net_guid'] not in inst: inst[d['actor_net_guid']]=i['net_guid']
    elif 'BlindManagerComponent"' in l and 'ActiveBlinds' in l:
        d=json.loads(l)
        for b in d['payload']['ActiveBlinds'] or []:
            if not b or not b.get('BlindConfig'): continue
            k=(d['actor_net_guid'],b.get('BlindId'),b.get('EffectId'))
            if k not in blinds: blinds[k]=dict(t=d['time_ms'],victim=d['actor_net_guid'],cfg=(b['BlindConfig'].get('path') or '').split('.')[-1],dur=b.get('InitialDuration') or 0,cause=(b.get('CausingActor') or {}).get('net_guid'))
out=[]
for a,(t,arch,loc) in spawn.items():
    m=rx.match(arch); out.append(dict(a=a,t=t,t1=close.get(a),code=m.group(1),slot=m.group(2),name=m.group(3),x=loc['x'],y=loc['y'],inst=inst.get(a)))
json.dump(dict(abil=out),open(f'{OUT}/abil_all.json','w'))
old={}
try: old=json.load(open(f'{OUT}/blinds.json'))
except Exception: pass
old['blinds']=list(blinds.values()); json.dump(old,open(f'{OUT}/blinds.json','w'))
print(OUT[-8:],'objs',len(out),'with inst',sum(1 for o in out if o['inst']),'blinds',len(blinds))
c=collections.Counter((o['code'],o['name']) for o in out); print(c.most_common(12))
