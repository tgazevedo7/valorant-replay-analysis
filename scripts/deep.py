# Analises mais profundas: (1) o puxao limpou o lugar? (2) entradas no site: os lugares onde defensores costumam ficar foram checados com a mira?
# Le replay2d/data/<id>.json + <id>/summary.json + replay2d/maps/maps.json -> achados_profundo.json e momentos "limpa"/"entrada" no JSON do replay
import os, json, glob, base64, collections, numpy as np
OUT = os.path.expanduser(os.environ.get('VRA_OUT', '~/vod-export'))
wrap = lambda a: (a + 180) % 360 - 180
def load_maps():
    raw = open(f'{OUT}/replay2d/maps/maps.json', 'rb').read()
    for enc in ('utf-8-sig', 'utf-16'):
        try: return json.loads(raw.decode(enc))['data']
        except Exception: pass
    return []
MAPS = {m.get('displayName'): m for m in load_maps()}
def side_of(first, r):
    o = 'defender' if first == 'attacker' else 'attacker'
    return first if r < 12 else (o if r < 24 else (first if (r - 24) % 2 == 0 else o))
M = []
for VJ in sorted(glob.glob(f'{OUT}/replay2d/data/*.json')):
    V = json.load(open(VJ)); sp = f"{OUT}/{V['id']}/summary.json"
    if not os.path.exists(sp) or V['map'] not in MAPS: continue
    S = json.load(open(sp)); N = len(V['players'])
    P = np.frombuffer(base64.b64decode(V['pos']), np.int16).reshape(V['nf'], N, 3).astype(np.int32)
    Z = np.frombuffer(base64.b64decode(V['posz']), np.int16).reshape(V['nf'], N).astype(np.int32) if V.get('posz') else None
    CO = [((c.get('superRegionName') or '').strip(), (c.get('regionName') or '').strip(), c['location']['x'], c['location']['y']) for c in MAPS[V['map']].get('callouts') or []]
    M.append(dict(V=V, VJ=VJ, S=S, N=N, P=P, Z=Z, CO=CO, first=S.get('first_role') or 'attacker'))
def helpers(m):
    V, P, Z, N = m['V'], m['P'], m['Z'], m['N']
    fr = lambda t: min(max(int(round((t - V['t0']) * V['fps'] / 1000)), 0), V['nf'] - 1)
    def rnd(t):
        r = 0
        for i, R in enumerate(V['rounds']):
            if t >= R['s'] - 35000: r = i
        return r
    def alive(i, t):
        r = rnd(t); s = V['rounds'][r]['s'] - 2000
        return not any(k[2] == i and s <= k[0] <= t for k in V['kills'])
    def place(x, y):
        c = min(m['CO'], key=lambda c: (c[2] - x) ** 2 + (c[3] - y) ** 2); return c[0], c[1]
    team = lambda i: V['players'][i]['t']
    return fr, rnd, alive, place, team
def double_exposed(m, victim, t):
    # exposicao dupla: na hora da morte havia pelo menos dois inimigos vivos a menos de 30 m, em direcoes separadas por
    # mais de 35 graus, e os dois com a mira voltada para a vitima (ate 45 graus) - assim nao conta quem olhava pra outro lado
    V, P = m['V'], m['P']; fr, rnd, alive, place, team = helpers(m)
    f = fr(t - 300); vx, vy = P[f, victim, 0], P[f, victim, 1]
    angs = []
    for i in range(m['N']):
        if team(i) == team(victim) or not alive(i, t - 200): continue
        dx, dy = vx - P[f, i, 0], vy - P[f, i, 1]
        if np.hypot(dx, dy) < 3000:
            aim_to_victim = np.degrees(np.arctan2(dy, dx))
            if abs(wrap(aim_to_victim - P[f, i, 2] / 100.0)) <= 45:
                angs.append(np.degrees(np.arctan2(-dy, -dx)))
    return any(abs(wrap(a - b)) > 35 for a in angs for b in angs)
# ---------- 1) puxao ----------
dists = []
for m in M:
    V, P = m['V'], m['P']; fr, rnd, alive, place, team = helpers(m)
    if V['players'][0]['c'] != 'Paprika': continue
    for a in V['abil']:
        if a[2] != 0 or a[8] != 'puxão': continue
        f = fr(a[0])
        for c in V.get('ctrl', []):
            if c[2] == 'pull' and c[4] == 0 and a[0] - 300 <= c[0] <= a[0] + 1500 and team(c[1]) != 'me':
                dists.append(float(np.hypot(P[f, c[1], 0] - a[5], P[f, c[1], 1] - a[6])))
R = float(np.percentile(dists, 90)) if dists else 600
pulls = []; cat = collections.Counter(); left_kill = 0; empty_entered = 0
for m in M:
    V, P, Z = m['V'], m['P'], m['Z']; fr, rnd, alive, place, team = helpers(m)
    if V['players'][0]['c'] != 'Paprika': continue
    moms = []
    for a in V['abil']:
        if a[2] != 0 or a[8] != 'puxão': continue
        t = a[0]; f = fr(t); x, y = a[5], a[6]; r = rnd(t)
        caught = {c[1] for c in V.get('ctrl', []) if c[2] == 'pull' and c[4] == 0 and t - 300 <= c[0] <= t + 1500 and team(c[1]) != 'me'}
        tj = [q for q in V.get('traj', []) if q[2] == 0 and q[3] == 'E' and q[0] - 200 <= t <= q[0] + max(q[1], q[5][-4]) + 800]
        zp = tj[-1][5][-1] if tj else None
        there = set()
        for i in range(m['N']):
            if team(i) == 'me' or not alive(i, t): continue
            d = np.hypot(P[f, i, 0] - x, P[f, i, 1] - y)
            dz = abs(Z[f, i] - zp) if (Z is not None and zp is not None) else 0
            if d <= R and dz < 350: there.add(i)
        left = there - caught
        if caught and not left: k = 'pegou todos'
        elif caught and left: k = 'deixou alguém'
        elif there: k = 'não pegou quem estava lá'
        else: k = 'lugar vazio'
        cat[k] += 1
        # quem ficou matou alguem do seu time em ate 6 s?
        lk = [kk for kk in V['kills'] if kk[1] in left and team(kk[2]) == 'me' and t <= kk[0] <= t + 6000]
        if lk: left_kill += 1
        # lugar vazio: voce entrou (chegou a 8 m do centro) em ate 4 s?
        ent = False
        if k == 'lugar vazio':
            for ff in range(f, min(f + 40, V['nf'])):
                if np.hypot(P[ff, 0, 0] - x, P[ff, 0, 1] - y) < 800: ent = True; break
            empty_entered += ent
        kill4 = [kk for kk in V['kills'] if kk[2] in caught and team(kk[1]) == 'me' and t <= kk[0] <= t + 4000]
        pl = place(x, y); nm = lambda i: V['players'][i]['n']
        txt = f"R{r+1} · puxão em {(pl[0]+' '+pl[1]).strip()}: "
        if k == 'lugar vazio': txt += 'ninguém lá' + (' · você entrou logo depois' if ent else '')
        else:
            txt += f"{len(there)} perto, pegou {len(caught)}"
            if left: txt += ' · ficou ' + ', '.join(nm(i) for i in left)
            if lk: txt += ' · ' + '; '.join(f"{nm(kk[1])} matou {nm(kk[2]) if kk[2] else 'você'}" for kk in lk)
            if kill4: txt += f" · {len(kill4)} puxado(s) morreram em 4 s"
        moms.append([int(t) + 1000, txt, 'limpa'])
        pulls.append(dict(m=V['id'], map=V['map'], side=side_of(m['first'], r), r=r + 1, place=pl, cat=k, there=len(there), caught=len(caught), left=len(left), left_killed=bool(lk), entered=ent, kill4=len(kill4)))
    m['moms_limpa'] = moms
# ---------- 2) entradas no site ----------
spots = collections.defaultdict(list)   # (map, site) -> lista de posicoes de defensores atirando
for m in M:
    V, P = m['V'], m['P']; fr, rnd, alive, place, team = helpers(m)
    for s in V['shots']:
        t, i = s[0], s[1]; r = rnd(t); R0 = V['rounds'][r]
        if not (R0['s'] <= t <= R0['e']): continue
        my = side_of(m['first'], r)
        defender = (team(i) == 'me') == (my == 'defender')
        if not defender: continue
        f = fr(t); pl = place(P[f, i, 0], P[f, i, 1])
        if pl[0] in ('A', 'B', 'C'): spots[(V['map'], pl[0])].append((int(P[f, i, 0]), int(P[f, i, 1])))
SP = {}
for key, pts in spots.items():
    g = collections.Counter((x // 300, y // 300) for x, y in pts)
    cells = []
    for (cx, cy), n in g.most_common():
        if n < 6: break
        if any(abs(cx - a) <= 1 and abs(cy - b) <= 1 for a, b, _ in cells): continue
        nb = [(x, y) for x, y in pts if abs(x // 300 - cx) <= 1 and abs(y // 300 - cy) <= 1]
        cells.append((cx, cy, nb))
    SP[key] = [(float(np.mean([p[0] for p in nb])), float(np.mean([p[1] for p in nb])), len(nb)) for cx, cy, nb in cells[:8]]
entries = []
for m in M:
    V, P = m['V'], m['P']; fr, rnd, alive, place, team = helpers(m); moms = []
    nm = lambda i: V['players'][i]['n']
    for r, R0 in enumerate(V['rounds']):
        if side_of(m['first'], r) != 'attacker': continue
        death = next((k for k in V['kills'] if k[2] == 0 and R0['s'] - 2000 <= k[0] <= R0['e'] + 3000), None)
        tend = min(R0['e'], death[0]) if death else R0['e']
        tE = None; site = None
        for t in range(int(R0['s']), int(tend), 200):
            f = fr(t); pl = place(P[f, 0, 0], P[f, 0, 1])
            if pl[0] in ('A', 'B', 'C') and 'site' in pl[1].lower(): tE, site = t, pl[0]; break
        if tE is None: continue
        sp = SP.get((V['map'], site), [])
        fE = fr(tE); ex, ey = P[fE, 0, 0], P[fE, 0, 1]
        near = [s for s in sp if np.hypot(s[0] - ex, s[1] - ey) < 2500]
        checked = []
        for sx, sy, n in near:
            ok = False
            for ff in range(fr(tE - 3000), fr(tE) + 1):
                ang = abs(wrap(np.degrees(np.arctan2(sy - P[ff, 0, 1], sx - P[ff, 0, 0])) - P[ff, 0, 2] / 100))
                if ang <= 10: ok = True; break
            checked.append(ok)
        dinfo = None
        if death and tE <= death[0] <= tE + 8000:
            k = death[1]; fd = fr(death[0] - 300)
            kx, ky = P[fd, k, 0], P[fd, k, 1]
            ang = abs(wrap(np.degrees(np.arctan2(ky - P[fd, 0, 1], kx - P[fd, 0, 0])) - P[fd, 0, 2] / 100))
            at = [j for j, s in enumerate(near) if np.hypot(s[0] - kx, s[1] - ky) < 450]
            dinfo = dict(ang=round(float(ang)), killer=nm(k), at_spot=bool(at), spot_checked=(checked[at[0]] if at else None), kpl=place(kx, ky))
            dinfo['double_exposed'] = double_exposed(m, 0, death[0])
        entries.append(dict(m=V['id'], map=V['map'], r=r + 1, site=site, n=len(near), checked=sum(checked), died=dinfo is not None, death=dinfo, t=int(tE)))
        txt = f"R{r+1} · entrada no bomb {site}: a mira passou por {sum(checked)} de {len(near)} lugares comuns"
        if dinfo:
            txt += f" · morreu para {dinfo['killer']} em {(dinfo['kpl'][0]+' '+dinfo['kpl'][1]).strip()}"
            txt += ' (fora da sua mira)' if dinfo['ang'] > 45 else ''
            if dinfo['at_spot']: txt += ' · lugar comum ' + ('checado antes' if dinfo['spot_checked'] else 'que você não checou')
        moms.append([int(tE), txt, 'entrada'])
    m['moms_entrada'] = moms
# ---------- saida ----------
for m in M:
    V = m['V']
    V['moments'] = [x for x in V['moments'] if x[2] not in ('limpa', 'entrada')] + m.get('moms_limpa', []) + m.get('moms_entrada', [])
    V['moments'].sort(key=lambda x: x[0])
    V['spots'] = {k[1]: [[round(a), round(b), n] for a, b, n in v] for k, v in SP.items() if k[0] == V['map']}
    json.dump(V, open(m['VJ'], 'w'), separators=(',', ':'), ensure_ascii=False)
expo = collections.Counter()
for m in M:
    V = m['V']; fr, rnd, alive, place, team = helpers(m)
    for k in V['kills']:
        t, a, v = k
        R0 = V['rounds'][rnd(t)]
        if not (R0['s'] - 2000 <= t <= R0['e'] + 3000): continue
        who = 'me' if v == 0 else 'lob'
        de = double_exposed(m, v, t)
        traded = any(x[2] == a and team(x[1]) == team(v) and t < x[0] <= t + 3000 for x in V['kills'])
        expo[(who, 'n')] += 1; expo[(who, 'dupla')] += de
        if v == 0: expo[('me', 'dupla_trade' if de else 'simples_trade')] += traded; expo[('me', 'n_dupla' if de else 'n_simples')] += 1
# ---------- 3) dash x preparacao (bang/puxao antes) ----------
dash = collections.Counter(); per_round = collections.Counter()
for m in M:
    V = m['V']; fr, rnd, alive, place, team = helpers(m)
    if V['players'][0]['c'] != 'Paprika': continue
    dsh = [a[0] for a in V['abil'] if a[2] == 0 and a[8] == 'dash']
    prep = [f[0] for f in V.get('flashes', []) if f[2] == 0] + [a[0] for a in V['abil'] if a[2] == 0 and a[8] == 'puxão']
    rounds_used = collections.defaultdict(set)
    for t in dsh: rounds_used['C'].add(rnd(t))
    for f in V.get('flashes', []):
        if f[2] == 0: rounds_used['Q'].add(rnd(f[0]))
    per_round['rounds'] += len(V['rounds']); per_round['C'] += len(rounds_used['C']); per_round['Q'] += len(rounds_used['Q'])
    mdp = f"{OUT}/{V['id']}/mine_duels.json"; md = json.load(open(mdp)) if os.path.exists(mdp) else []
    for t in dsh:
        k = 'com_prep' if any(t - 4000 <= x <= t + 300 for x in prep) else 'seco'
        du = [d for d in md if t <= d['te'] <= t + 3000 and (d.get('won') or d.get('lost'))]
        dash[f'{k}_n'] += 1; dash[f'{k}_duelo'] += bool(du); dash[f'{k}_duelos'] += len(du); dash[f'{k}_duelos_ganhos'] += sum(1 for d in du if d.get('won'))
        dash[f'{k}_morreu3s'] += any(kk[2] == 0 and t <= kk[0] <= t + 3000 for kk in V['kills'])
        dash[f'{k}_kill3s'] += any(kk[1] == 0 and t <= kk[0] <= t + 3000 for kk in V['kills'])
E = entries; D = [e for e in E if e['died']]
summ = dict(pull_radius_m=round(R / 100, 1), pulls=len(pulls), pull_cat=dict(cat), pull_left_killed=left_kill, empty_entered=empty_entered,
            entries=len(E), entries_with_spots=sum(1 for e in E if e['n']), spots_checked=sum(e['checked'] for e in E), spots_total=sum(e['n'] for e in E),
            all_checked=sum(1 for e in E if e['n'] and e['checked'] == e['n']), deaths_on_entry=len(D),
            death_out_of_view=sum(1 for e in D if e['death']['ang'] > 45), death_at_spot=sum(1 for e in D if e['death']['at_spot']),
            death_at_unchecked_spot=sum(1 for e in D if e['death']['at_spot'] and not e['death']['spot_checked']),
            entry_deaths_double=sum(1 for e in D if e['death'].get('double_exposed')),
            exposure={f'{a}_{b}': v for (a, b), v in expo.items()},
            dash=dict(dash), rounds_with=dict(per_round))
json.dump(dict(summary=summ, pulls=pulls, entries=entries, spots={f'{k[0]} {k[1]}': v for k, v in SP.items()}), open(f'{OUT}/achados_profundo.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(summ, ensure_ascii=False))
