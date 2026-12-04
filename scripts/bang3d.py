# Bang em 3D: para cada bang sua, quem estava perto do estouro, se estava olhando pra ela e a altura do estouro em relacao a cada um
import os, json, glob, base64, collections, numpy as np
OUT = os.path.expanduser(os.environ.get('VRA_OUT', '~/vod-export'))
NEAR = 1500
wrap = lambda a: (a + 180) % 360 - 180
rows = []
for VJ in sorted(glob.glob(f'{OUT}/replay2d/data/*.json')):
    V = json.load(open(VJ)); N = len(V['players'])
    if V['players'][0]['c'] != 'Paprika': continue
    P = np.frombuffer(base64.b64decode(V['pos']), np.int16).reshape(V['nf'], N, 3).astype(np.int32)
    Z = np.frombuffer(base64.b64decode(V['posz']), np.int16).reshape(V['nf'], N).astype(np.int32) if V.get('posz') else None
    fr = lambda t: min(max(int(round((t - V['t0']) * V['fps'] / 1000)), 0), V['nf'] - 1)
    tr = {x[0]: x for x in V.get('traj', []) if x[2] == 0}
    for q in V.get('flashes', []):
        if q[2] != 0: continue
        t, tp, px, py = q[0], q[1], q[5], q[6]
        x = next((tr[k] for k in tr if abs(k - t) < 120), None)
        pz = x[5][-1] if x else None
        f = fr(tp)
        dead = {k[2] for k in V['kills'] if k[0] < tp and k[0] > tp - 120000 and any(R['s'] - 2000 <= k[0] <= tp for R in V['rounds'] if R['s'] - 2000 <= tp <= R['e'] + 3000)}
        hit = {h[0]: h[1] for h in q[8]}
        for i in range(N):
            if i in dead: continue
            ex, ey = P[f, i, 0], P[f, i, 1]; d = float(np.hypot(px - ex, py - ey))
            if d > NEAR: continue
            ang = abs(wrap(np.degrees(np.arctan2(py - ey, px - ex)) - P[f, i, 2] / 100))
            dz = (pz - Z[f, i]) if (Z is not None and pz is not None) else None
            rows.append(dict(m=V['id'], map=V['map'], t=t, who='voce' if i == 0 else ('aliado' if V['players'][i]['t'] == 'me' else 'inimigo'),
                             dist=round(d / 100, 1), ang=round(ang), dz=None if dz is None else round(dz / 100, 1), blind=round(hit.get(i, 0), 2)))
json.dump(rows, open(f'{OUT}/bang3d.json', 'w'), ensure_ascii=False, indent=0)
E = [r for r in rows if r['who'] == 'inimigo']
def cat(a): return 'de frente (até 50°)' if a <= 50 else ('de lado (50–100°)' if a <= 100 else 'de costas (mais de 100°)')
c = collections.defaultdict(lambda: [0, 0])
for r in E: c[cat(r['ang'])][0] += 1; c[cat(r['ang'])][1] += r['blind'] >= 0.5
print('inimigos perto do estouro', len(E)); [print(' ', k, v) for k, v in c.items()]
fm = [r for r in E if r['ang'] <= 50 and r['blind'] < 0.5]
print('de frente e nao cegou', len(fm), [(r['map'], r['dist'], r['dz'], r['blind']) for r in fm])
dz = [r['dz'] for r in E if r['dz'] is not None]
print('altura estouro - inimigo (m): mediana', np.median(dz) if dz else None, 'n', len(dz))
me = [r for r in rows if r['who'] == 'voce']
print('voce perto do estouro', len(me), 'de frente', sum(r['ang'] <= 50 for r in me), 'te cegou', sum(r['blind'] >= 1 for r in me), [(r['ang'], r['blind']) for r in me if r['blind'] >= 1])
