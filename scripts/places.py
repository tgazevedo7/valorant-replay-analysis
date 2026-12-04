# Analise por lugar: duelos, kills, mortes, trades e habilidades separados por mapa, lado e callout.
# Le replay2d/data/<id>.json (+ <id>/summary.json e <id>/mine_duels.json) de todas as partidas -> achados_lugares.json e replay2d/lugares.json
import os, sys, json, glob, base64, collections, numpy as np
OUT = os.path.expanduser(os.environ.get('VRA_OUT', '~/vod-export'))
def load_maps():
    raw = open(f'{OUT}/replay2d/maps/maps.json', 'rb').read()
    for enc in ('utf-8-sig', 'utf-16'):
        try: return json.loads(raw.decode(enc))['data']
        except Exception: pass
    return []
MAPS = {m.get('displayName'): m for m in load_maps()}
TRADE_MS, ISO_U, NEAR_POP = 3000, 1100, 1500
def side_of(first, r):
    other = 'defender' if first == 'attacker' else 'attacker'
    if r < 12: return first
    if r < 24: return other
    return first if (r - 24) % 2 == 0 else other
LBL = {'Paprika': {'Q': 'bang', 'E': 'puxão', 'X': 'ult', 'C': 'dash'}}
agg = collections.defaultdict(lambda: collections.defaultdict(float))
abil = collections.defaultdict(lambda: collections.defaultdict(float))
events = []; seen_maps = collections.Counter()
for VJ in sorted(glob.glob(f'{OUT}/replay2d/data/*.json')):
    V = json.load(open(VJ)); mid = V['id']
    sp = f'{OUT}/{mid}/summary.json'
    if not os.path.exists(sp): continue
    S = json.load(open(sp)); first = S.get('first_role') or 'attacker'
    md = json.load(open(f'{OUT}/{mid}/mine_duels.json')) if os.path.exists(f'{OUT}/{mid}/mine_duels.json') else []
    m = MAPS.get(V['map']) or {}
    CO = [((c.get('superRegionName') or '').strip(), (c.get('regionName') or '').strip(), c['location']['x'], c['location']['y']) for c in m.get('callouts') or []]
    if not CO: continue
    seen_maps[V['map']] += 1
    N = len(V['players']); P = np.frombuffer(base64.b64decode(V['pos']), np.int16).reshape(V['nf'], N, 3).astype(np.int32)
    t0, fps = V['t0'], V['fps']
    def at(i, t):
        f = min(max(int(round((t - t0) * fps / 1000)), 0), V['nf'] - 1); return P[f, i, 0], P[f, i, 1]
    def place(x, y):
        c = min(CO, key=lambda c: (c[2] - x) ** 2 + (c[3] - y) ** 2); return c[0], c[1]
    ally = [i for i, p in enumerate(V['players']) if p['t'] == 'me']
    rounds = V['rounds']
    def rnd(t):
        r = 0
        for i, R in enumerate(rounds):
            if t >= R['s'] - 35000: r = i
        return r
    K = V['kills']
    nm = lambda i: V['players'][i]['n']
    def add(r, key, v=1, sub=None):
        sd = side_of(first, r)
        for k in ((V['map'], sd, sub[0], sub[1]), (V['map'], sd, sub[0], '*')):
            agg[k][key] += v
    for r, R in enumerate(rounds):
        rk = [k for k in K if R['s'] - 2000 <= k[0] <= R['e'] + 3000]
        death = next((k for k in rk if k[2] == 0), None)
        tend = min(R['e'], death[0]) if death else R['e']
        # tempo vivo por lugar (1 amostra por segundo de round)
        for t in range(int(R['s']), int(tend), 1000):
            add(r, 'sec', 1, place(*at(0, t)))
        add(r, 'rounds_alive_start', 0, place(*at(0, R['s'])))
        first_k = rk[0] if rk else None
        for k in rk:
            t, a, v = k
            if a == 0 and v != 0 and V['players'][v]['t'] != 'me':
                pl = place(*at(0, t)); add(r, 'kills', 1, pl)
                if k is first_k: add(r, 'first_kill', 1, pl)
                events.append([mid, t, 'kill', V['map'], side_of(first, r), pl[0], pl[1], f"R{r+1} · você matou {nm(v)}"])
            if v == 0:
                pl = place(*at(0, t)); add(r, 'deaths', 1, pl)
                if k is first_k: add(r, 'first_death', 1, pl)
                dead = {x[2] for x in rk if x[0] < t}
                mx, my = at(0, t)
                dists = [np.hypot(*(np.array(at(i, t)) - (mx, my))) for i in ally if i != 0 and i not in dead]
                iso = bool(dists) and round(min(dists) / 100) >= ISO_U / 100
                traded = any(x[2] == a and x[1] in ally and t < x[0] <= t + TRADE_MS for x in rk)
                if iso: add(r, 'deaths_iso', 1, pl)
                if traded: add(r, 'deaths_traded', 1, pl)
                kp = place(*at(a, t))
                events.append([mid, t, 'death', V['map'], side_of(first, r), pl[0], pl[1], f"R{r+1} · morreu para {nm(a)}" + (f" (ele em {(kp[0]+' '+kp[1]).strip()})" if kp != pl else '') + (' · isolado' if iso else '') + (' · teve trade' if traded else '')])
    for d in md:
        if not (d.get('won') or d.get('lost')): continue
        t = d['te']; r = rnd(t); pl = place(*at(0, t))
        add(r, 'duels', 1, pl); add(r, 'duels_won', 1 if d.get('won') else 0, pl)
        if d.get('spd', 0) > 150: add(r, 'duels_moving', 1, pl); add(r, 'duels_moving_won', 1 if d.get('won') else 0, pl)
    # habilidades suas (com trajetoria)
    mycode = V['players'][0]['c']
    myfl = [q for q in V.get('flashes', []) if q[2] == 0]
    items = [('flash', q) for q in myfl] + [('traj', x) for x in V.get('traj', []) if x[2] == 0 and not any(abs(q[0] - x[0]) < 120 for q in myfl)]
    for kind, x in items:
        if kind == 'flash':
            t = x[0]; end = x[1]; a = place(x[3], x[4]); b = place(x[5], x[6]); slot = 'Q' if mycode == 'Paprika' else 'flash'
        else:
            f = x[5]; t = x[0]; a = place(f[1], f[2]); b = place(f[-3], f[-2]); end = t + max(x[1], f[-4]); slot = x[3]
        r = rnd(t); sd = side_of(first, r)
        lab = LBL.get(mycode, {}).get(slot, slot)
        res = dict(use=1)
        fl = [x] if kind == 'flash' else []
        if fl:
            q = fl[0]
            res['blind_enemy'] = sum(1 for h in q[8] if V['players'][h[0]]['t'] != 'me' and h[1] >= 0.5)
            res['graze_enemy'] = sum(1 for h in q[8] if V['players'][h[0]]['t'] != 'me' and h[1] < 0.5)
            res['blind_self'] = int(any(h[0] == 0 and h[1] >= 1 for h in q[8]))
            res['blind_ally'] = sum(1 for h in q[8] if h[0] in ally and h[0] != 0 and h[1] >= 1)
            dead = {k[2] for k in K if k[0] < q[1] and k[0] >= rounds[r]['s'] - 2000}
            res['enemy_near'] = int(any(np.hypot(*(np.array(at(i, q[1])) - (q[5], q[6]))) < NEAR_POP for i in range(N) if V['players'][i]['t'] != 'me' and i not in dead))
            res['hit'] = int(res['blind_enemy'] > 0); res['near_hit'] = int(res['hit'] and res['enemy_near']); res['near_miss'] = int(res['enemy_near'] and not res['hit'])
        kinds = {'E': ('pull',), 'X': ('lift',)}.get(slot) if mycode == 'Paprika' else None
        if kinds:
            vs = {c[1] for c in V.get('ctrl', []) if c[4] == 0 and c[2] in kinds and t <= c[0] <= end + 1500}
            res['enemies'] = sum(1 for v in vs if V['players'][v]['t'] != 'me'); res['hit'] = int(res['enemies'] > 0)
            res['ally_hit'] = sum(1 for v in vs if v in ally and v != 0)
        res['kill3'] = int(any(k[1] == 0 and end <= k[0] <= end + 3000 for k in K))
        res['died3'] = int(any(k[2] == 0 and t <= k[0] <= end + 3000 for k in K))
        for key in ((V['map'], sd, lab, a[0], a[1], b[0], b[1]), (V['map'], sd, lab, a[0], a[1], '*', '*'), (V['map'], '*', lab, '*', '*', '*', '*')):
            for kk, vv in res.items(): abil[key][kk] += vv
            abil[key]['n'] = abil[key].get('n', 0)
    # dash (sem trajetoria: usa o ponto do dash)
    for ab in V.get('abil', []):
        if ab[2] != 0 or ab[8] != 'dash': continue
        t = ab[0]; r = rnd(t); sd = side_of(first, r); a = place(ab[5], ab[6])
        res = dict(use=1, kill3=int(any(k[1] == 0 and t <= k[0] <= t + 3000 for k in K)), died3=int(any(k[2] == 0 and t <= k[0] <= t + 3000 for k in K)))
        for key in ((V['map'], sd, 'dash', a[0], a[1], '*', '*'), (V['map'], '*', 'dash', '*', '*', '*', '*')):
            for kk, vv in res.items(): abil[key][kk] += vv
# saida
rows = []
for (mp, sd, sup, reg), v in agg.items():
    d = dict(map=mp, side=sd, area=sup, place=reg, **{k: round(x, 1) for k, x in v.items()})
    rows.append(d)
arows = []
for (mp, sd, lab, sa, ra, sb, rb), v in abil.items():
    arows.append(dict(map=mp, side=sd, ability=lab, from_area=sa, from_place=ra, to_area=sb, to_place=rb, **{k: int(x) for k, x in v.items() if k != 'n'}))
json.dump(dict(matches=dict(seen_maps), places=rows, abilities=arows), open(f'{OUT}/achados_lugares.json', 'w'), ensure_ascii=False, indent=1)
lug = [[r['map'], r['side'], (r['area'] + ' ' + r['place']).strip(), int(r.get('kills', 0)), int(r.get('deaths', 0)), int(r.get('duels', 0)), int(r.get('duels_won', 0)), int(r.get('deaths_iso', 0)), round(r.get('sec', 0) / 60, 1)] for r in rows if r['place'] != '*']
json.dump(dict(cols=['map', 'side', 'place', 'kills', 'deaths', 'duels', 'duels_won', 'deaths_iso', 'min'], rows=lug, matches=dict(seen_maps)), open(f'{OUT}/replay2d/lugares.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('partidas', sum(seen_maps.values()), dict(seen_maps), 'lugares', len(rows), 'habilidades', len(arows), 'eventos', len(events))
