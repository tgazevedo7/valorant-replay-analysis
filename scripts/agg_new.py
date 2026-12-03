import json,os,statistics as stt,collections
H=os.path.expanduser(os.environ.get('VRA_DATA','~/vra-data')); OUT=os.path.expanduser(os.environ.get('VRA_OUT','~/vod-export'))
S=sorted(d for d in os.listdir(OUT) if os.path.exists(f'{OUT}/{d}/extra_an.json'))
MAP={s:json.load(open(f'{OUT}/{s}/header.json')).get('map',s) for s in S}
TIER={18:'Diamante 1',19:'Diamante 2',20:'Diamante 3',21:'Ascendente 1',22:'Ascendente 2',23:'Ascendente 3',14:'Ouro 3',15:'Platina 1',16:'Platina 2',17:'Platina 3',9:'Prata 1',24:'Imortal 1'}
A=dict(E=0,pulls_hit=0,en_caught=0,al_caught=0,pulled_died=0,my_kill_pulled=0,conc=0,conc_died=0,Q=0,C=0,X=0,ult_hit=0,en_lifted=0,lifted_died=0,al_lifted=0,rounds=0)
per=[]; me_g=collections.Counter(); lob_g=collections.Counter(); me_adr=[]; lob_adr=[]; me_steps=[0,0,0]; lob_steps=[0,0,0]
md_tot=collections.Counter(); lob_util=collections.Counter(); assists=collections.Counter(); spike=collections.Counter(); drops=collections.Counter(); tiers=[]; weap=collections.defaultdict(collections.Counter)
for s in S:
    o=json.load(open(f'{OUT}/{s}/extra_an.json')); me=[k for k in o['gun'] if k.endswith('*')][0]; nr0=o['rounds']
    sc=json.load(open(f'{OUT}/{s}/summary.json'))['score']; nr=sum(sc.values()); fac=nr0/nr
    for v in o['gun'].values(): v['adr']=round(v['adr']*fac,1)
    for v in o['steps'].values(): v['per_round']=round(v['per_round']*fac,1); v['near_enemy_per_round']=round(v['near_enemy_per_round']*fac,1)
    a=o['abilities'].get(me); row=dict(id=s,map=MAP[s],agent=me.split(' (')[0],rounds=nr)
    if a:
        A['rounds']+=nr; A['E']+=a['E_casts']; A['Q']+=a['Q_casts']; A['C']+=a['C_dashes']; A['X']+=a['X_uses']
        ph=[p for p in a['pulls'] if p['enemies']]; A['pulls_hit']+=len(ph); A['en_caught']+=sum(len(p['enemies']) for p in a['pulls']); A['al_caught']+=sum(len(p['allies']) for p in a['pulls'])
        A['pulled_died']+=sum(len(p['died']) for p in a['pulls']); A['my_kill_pulled']+=sum(p['my_kill'] for p in a['pulls'])
        ce=[c for c in a['concs'] if c['enemy']]; A['conc']+=len(ce); A['conc_died']+=sum(1 for c in ce if c['died'])
        uh=[u for u in a['ults'] if u['enemies']]; A['ult_hit']+=len(uh); A['en_lifted']+=sum(len(u['enemies']) for u in a['ults']); A['lifted_died']+=sum(len(u['died']) for u in a['ults']); A['al_lifted']+=sum(len(u['allies']) for u in a['ults'])
        row.update(E=a['E_casts'],pulls_hit=len(ph),en_caught=sum(len(p['enemies']) for p in a['pulls']),conc=len(ce),Q=a['Q_casts'],C=a['C_dashes'],X=a['X_uses'],ult_hit=len(uh))
    for k,v in o['gun'].items():
        n=v['hits']; h=round((v['hs'] or 0)*n/100); l=round((v['ls'] or 0)*n/100)
        tgt=me_g if k==me else lob_g
        tgt['hits']+=n; tgt['head']+=h; tgt['leg']+=l; tgt['wall']+=v['wall']
        (me_adr if k==me else lob_adr).append(v['adr'])
    for k,v in o['steps'].items():
        t=me_steps if k==me else lob_steps; t[0]+=v['per_round']*nr; t[1]+=v['near_enemy_per_round']*nr; t[2]+=nr
    md=o['mydeaths']
    if a:
        md_tot['deaths']+=len(md); md_tot['Q']+=sum(1 for d in md if d['Q']>0); md_tot['E']+=sum(1 for d in md if d['E']>0); md_tot['C']+=sum(1 for d in md if d['C']>0); md_tot['ult']+=sum(1 for d in md if d['ult'])
        md_tot['full_start']+=o['ult'][me]['rounds_full_at_start']
    for k,v in o['util'].items():
        if k==me: continue
        lob_util['deaths']+=v['deaths']; lob_util['ult']+=v['ult_ready_deaths']; lob_util['any']+=round((v['any_unused_pct'] or 0)*v['deaths']/100)
    for tag,n in (o['assists'].get(me) or {}).items(): assists[tag]+=n
    for x in o['spike']:
        if x['me']: spike[x['ev']]+=1
    drops['given']+=o['econ'][me]['drops_given']; drops['recv']+=o['econ'][me]['drops_recv']
    lt=[v['tier'] for v in o['lobby'].values() if v['tier']]; tiers.append(dict(map=MAP[s], avg=round(sum(lt)/len(lt),1), max=max(lt), min=min(lt)))
    for w,c in o['myweap'].items(): weap[w].update(c)
    row.update(hs=o['gun'][me]['hs'], hs_lobby=round(stt.median([v['hs'] for k,v in o['gun'].items() if k!=me and v['hits']>=15 and v['hs'] is not None]),1), adr=o['gun'][me]['adr'], adr_lobby=round(stt.median([v['adr'] for k,v in o['gun'].items() if k!=me]),1),
               steps=o['steps'][me]['per_round'], near=o['steps'][me]['near_enemy_per_round'], near_lobby=round(stt.median([v['near_enemy_per_round'] for k,v in o['steps'].items() if k!=me]),1),
               ult_ready_deaths=o['util'][me]['ult_ready_deaths'], deaths=o['util'][me]['deaths'], lobby_tier=tiers[-1]['avg'])
    per.append(row)
res=dict(per=per, hush=A, gun=dict(me_hs=round(100*me_g['head']/me_g['hits'],1), lob_hs=round(100*lob_g['head']/lob_g['hits'],1), me_ls=round(100*me_g['leg']/me_g['hits'],1), lob_ls=round(100*lob_g['leg']/lob_g['hits'],1), me_hits=me_g['hits'], me_wall=me_g['wall'], me_adr=round(stt.mean(me_adr),1), lob_adr=round(stt.median(lob_adr),1)),
    weap={w:dict(c, hs=round(100*c['head']/max(1,sum(c.values())),1), n=sum(c.values())) for w,c in weap.items()},
    steps=dict(me=round(me_steps[0]/me_steps[2],1), lob=round(lob_steps[0]/lob_steps[2],1), me_near=round(me_steps[1]/me_steps[2],1), lob_near=round(lob_steps[1]/lob_steps[2],1)),
    util=dict(md_tot, lob_deaths=lob_util['deaths'], lob_ult_pct=round(100*lob_util['ult']/lob_util['deaths']), lob_any_pct=round(100*lob_util['any']/lob_util['deaths'])),
    assists=dict(assists), spike=dict(spike), drops=dict(drops), tiers=tiers)
json.dump(res, open(f'{OUT}/achados_extra.json','w'), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=0)[:4000])
