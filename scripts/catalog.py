import sys, re, json, collections
fn=sys.argv[1]; out=sys.argv[2]
rt=re.compile(r'"type":"([a-z_]+)"')
rp=re.compile(r'"(?:function_export_path|export_group_path)":"([^"]+)"')
cnt=collections.Counter(); keys=collections.defaultdict(collections.Counter); sample={}; first={}; last={}
with open(fn,'rb') as f:
    for line in f:
        head=line[:700].decode('utf-8','replace')
        m=rt.search(head); t=m.group(1) if m else '?'
        p=rp.search(head)
        k=t+' '+(p.group(1) if p else '')
        cnt[k]+=1
        n=cnt[k]
        if n<=30 or n%200==0:
            try: o=json.loads(line)
            except Exception: continue
            pl=o.get('payload')
            if isinstance(pl,dict):
                for kk in pl: keys[k][kk]+=1
            if k not in sample or (pl and not sample[k][1]):
                s=json.dumps(pl)[:500] if pl is not None else None
                sample[k]=(o.get('time_ms'), s)
                if t.startswith('valorant_') or t in('actor_spawned','actor_closed'):
                    sample[k]=(o.get('time_ms'), json.dumps({a:b for a,b in o.items() if a not in('packet_id',)})[:500])
res=[{'k':k,'n':n,'keys':dict(keys[k]),'sample':sample.get(k)} for k,n in cnt.most_common()]
json.dump(res,open(out,'w'),indent=0)
print(len(res),'distinct')
