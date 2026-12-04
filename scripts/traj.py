# Trajetoria dos projeteis (bang, puxao, flecha, granada...) a partir do extra.ndjson.gz -> chave "traj" no JSON do replay 2D
# uso: python3 traj.py <pasta_da_partida> <replay2d/data/<id>.json>
import sys, gzip, json, re, base64, numpy as np
D, VJ = sys.argv[1], sys.argv[2]
V = json.load(open(VJ))
P = np.frombuffer(base64.b64decode(V['pos']), np.int16).reshape(V['nf'], len(V['players']), 3)
t0, fps = V['t0'], V['fps']
PX = re.compile(r'Projectile_(?:([A-Za-z]+)_([A-Z0-9])|([A-Z0-9])_([A-Za-z]+))_(.+?)_C$')
SKIP = ('Cosmetic', 'Secondary', 'Tunnel', 'TrajectoryWarning')
OVR = {('Wraith','4'):'Ability2',('Wraith','E'):'Grenade',('Phoenix','Q'):'Grenade',('Thorne','E'):'Grenade',('Thorne','4'):'Ability1',('Thorne','Q'):'Ability2',
 ('Hunter','Q'):'Ability2',('Hunter','4'):'Ability1',('Hunter','E'):'Grenade',('Sarge','4'):'Ability2',('Sarge','E'):'Grenade',('Clay','E'):'Grenade',('Cable','4'):'Ability2'}
def icon(cd, slot, name):
    if cd == 'Deadeye': return cd+'_'+('Grenade' if 'Trap' in name else 'Ability2')
    return cd+'_'+(OVR.get((cd,slot)) or {'Q':'Ability1','E':'Ability2','4':'Grenade','C':'Grenade','X':'Ultimate'}.get(slot,'Ability1'))
codes = [p['c'] for p in V['players']]
def owner(cd, t, x, y):
    c = [i for i, k in enumerate(codes) if k == cd]
    if not c: return None
    if len(c) == 1: return c[0]
    f = min(max(int((t - t0) * fps / 1000), 0), V['nf'] - 1)
    return min(c, key=lambda i: (int(P[f, i, 0]) - x) ** 2 + (int(P[f, i, 1]) - y) ** 2)
pr = {}
with gzip.open(f'{D}/extra.ndjson.gz', 'rt') as f:
    for l in f:
        h = l[:60]
        if '"actor_spawned"' in h:
            if 'Projectile_' not in l[:700]: continue
            d = json.loads(l); a = d.get('archetype_path') or ''
            m = PX.search(a)
            if not m or any(s in a for s in SKIP) or 'Pickup' in a: continue
            cd, slot = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(3))
            lo = d.get('location') or {}
            pr[d['actor_net_guid']] = dict(t=d['time_ms'], cd=cd, slot=slot, name=m.group(5), pts=[(d['time_ms'], lo.get('x', 0), lo.get('y', 0), lo.get('z', 0))], end=None, red=None)
            continue
        if '"actor_closed"' in h:
            g = json.loads(l).get('actor_net_guid')
            if g in pr and pr[g]['end'] is None: pr[g]['end'] = json.loads(l)['time_ms']
            continue
        if '"actor_net_guid":' not in l[:200]: continue
        mg = re.search(r'"actor_net_guid":(\d+)', l[:200])
        g = int(mg.group(1)) if mg else None
        if g not in pr: continue
        if 'RedirectActivated' in l and pr[g]['red'] is None:
            pr[g]['red'] = json.loads(l)['time_ms']; continue
        if 'ReplicatedMovement' not in l: continue
        d = json.loads(l); rm = (d.get('payload') or {}).get('ReplicatedMovement')
        if not rm or not rm.get('location'): continue
        lo = rm['location']; px, py, pz = pr[g]['pts'][-1][1:]
        x, y, z = lo['x'], lo['y'], lo['z']
        if (x*100-px)**2 + (y*100-py)**2 < (x-px)**2 + (y-py)**2: x, y, z = x*100, y*100, z*100
        pr[g]['pts'].append((d['time_ms'], x, y, z))
out = []
for g, p in pr.items():
    pts = p['pts']
    if len(pts) < 2 or abs(pts[0][1]) + abs(pts[0][2]) < 1: continue
    o = owner(p['cd'], p['t'], pts[0][1], pts[0][2])
    if o is None: continue
    # tira pontos repetidos e saltos absurdos (> 6000 u em 100 ms)
    q = [pts[0]]
    for t, x, y, z in pts[1:]:
        if abs(x-q[-1][1]) + abs(y-q[-1][2]) < 5: continue
        if np.hypot(x-q[-1][1], y-q[-1][2]) > 6000 + 30*(t-q[-1][0]): continue
        q.append((t, x, y, z))
    if len(q) < 2: continue
    flat = []
    for t, x, y, z in q: flat += [int(t - p['t']), round(x), round(y), round(z)]
    end = p['end'] or q[-1][0]
    out.append([int(p['t']), int(max(end, q[-1][0]) - p['t']), o, {'4': 'C'}.get(p['slot'], p['slot']), icon(p['cd'], p['slot'], p['name']), flat, (int(p['red'] - p['t']) if p['red'] else None)])
out.sort()
V['traj'] = out
# momentos "Suas habilidades": de onde jogou -> onde parou, e o que pegou
CO = (V.get('mm') or {}).get('callouts') or []
near = lambda x, y: min(CO, key=lambda c: (c[1]-x)**2 + (c[2]-y)**2)[0].strip() if CO else ''
LBL = {'Paprika': {'Q': 'bang', 'E': 'puxão', 'X': 'ult', 'C': 'dash'}}
mycode = V['players'][0]['c']
def rnd(t):
    r = 0
    for i, R in enumerate(V['rounds']):
        if t >= R['s'] - 35000: r = i
    return r
nm = lambda i: V['players'][i]['n']
V['moments'] = [m for m in V['moments'] if m[2] != 'hab']
for x in out:
    if x[2] != 0: continue
    f = x[5]; a, b = near(f[1], f[2]), near(f[-3], f[-2]); end = x[0] + max(x[1], f[-4])
    lab = LBL.get(mycode, {}).get(x[3], x[3])
    txt = f"R{rnd(x[0])+1} · {lab}: {a}" + (f" → {b}" if b != a else '')
    res = []
    fl = [q for q in V.get('flashes', []) if q[2] == 0 and abs(q[0]-x[0]) < 120]
    if fl:
        en = [nm(h[0]) for h in fl[0][8] if V['players'][h[0]]['t'] != 'me' and h[1] >= 0.5]
        al = [nm(h[0]) for h in fl[0][8] if V['players'][h[0]]['t'] == 'me' and h[1] >= 1 and h[0] != 0]
        me = any(h[0] == 0 and h[1] >= 1 for h in fl[0][8])
        if en: res.append('cegou ' + ', '.join(en))
        if me: res.append('te cegou')
        if al: res.append('cegou ' + ', '.join(al) + ' (aliado)')
        if not res: res.append('não cegou ninguém')
    kinds = {'E': ('pull',), 'X': ('lift',)}.get(x[3]) if mycode == 'Paprika' else None
    if kinds:
        vs = sorted({c[1] for c in V.get('ctrl', []) if c[4] == 0 and c[2] in kinds and x[0] <= c[0] <= end + 1500})
        en = [nm(v) for v in vs if V['players'][v]['t'] != 'me']; al = [nm(v) for v in vs if V['players'][v]['t'] == 'me' and v != 0]
        if en: res.append('pegou ' + ', '.join(en))
        if al: res.append(('pegou ' if not en else 'e ') + ', '.join(al) + ' (aliado)')
        if not en and not al: res.append('não pegou ninguém')
    V['moments'].append([int(x[0]) + 1000, txt + (' · ' + '; '.join(res) if res else ''), 'hab'])
V['moments'].sort(key=lambda m: m[0])
json.dump(V, open(VJ, 'w'), separators=(',', ':'), ensure_ascii=False)
me = sum(1 for x in out if x[2] == 0)
print(V['id'], 'trajetorias', len(out), 'suas', me, 'pontos', sum(len(x[5])//4 for x in out))
