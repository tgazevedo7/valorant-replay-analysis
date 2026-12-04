# Direcao do movimento no 1o tiro (parado < 60 u/s / desacelerando 60-150 u/s, ainda preciso / frente-tras no W ou S e lateral no A ou D, >= 150 u/s) e pulo durante a rajada.
# Usa o JSON do replay 2D (posicao, mira e altura a 10 quadros/s) + a velocidade exata (128 Hz) ja salva em seqs.json/mine_duels.json.
# Acrescenta move_dir e jumped em <id>/seqs.json e <id>/mine_duels.json e gera achados_mov.json com o resumo de todas as partidas.
import os, json, glob, base64, collections, numpy as np
OUT = os.path.expanduser(os.environ.get('VRA_OUT', '~/vod-export'))
RIFLES = {'Vandal', 'Phantom'}
wrap = lambda a: (a + 180) % 360 - 180
def classify(spd, vx, vy, yaw):
    if spd < 60: return 'parado'
    if spd < 150: return 'desacelerando'  # Dentro da zona morta de rifle (~149 u/s): tiro preciso
    if np.hypot(vx, vy) < 1: return 'desacelerando'
    diff = abs(wrap(np.degrees(np.arctan2(vy, vx)) - yaw))
    return 'frente_tras' if (diff <= 40 or diff >= 140) else 'lateral'
agg = collections.defaultdict(lambda: collections.Counter())
for VJ in sorted(glob.glob(f'{OUT}/replay2d/data/*.json')):
    V = json.load(open(VJ)); mid = V['id']
    sp, dp = f'{OUT}/{mid}/seqs.json', f'{OUT}/{mid}/mine_duels.json'
    if not os.path.exists(sp): continue
    N = len(V['players']); P = np.frombuffer(base64.b64decode(V['pos']), np.int16).reshape(V['nf'], N, 3).astype(np.float64)
    Z = np.frombuffer(base64.b64decode(V['posz']), np.int16).reshape(V['nf'], N).astype(np.float64) if V.get('posz') else None
    def at(i, t):
        f = (t - V['t0']) * V['fps'] / 1000; f0 = int(np.clip(np.floor(f), 0, V['nf'] - 1)); f1 = min(f0 + 1, V['nf'] - 1); a = float(np.clip(f - f0, 0, 1))
        return P[f0, i] + (P[f1, i] - P[f0, i]) * a
    def vel(i, t):  # velocidade media nos 150 ms antes do tiro
        a, b = at(i, t - 150), at(i, t); return (b[0] - a[0]) / 0.15, (b[1] - a[1]) / 0.15, b[2] / 100
    def zrange(i, t0, t1):
        if Z is None: return None
        f0 = int(np.clip((t0 - 100 - V['t0']) * V['fps'] / 1000, 0, V['nf'] - 1)); f1 = int(np.clip((t1 + 100 - V['t0']) * V['fps'] / 1000, 0, V['nf'] - 1))
        zz = Z[f0:f1 + 1, i]; return float(zz.max() - zz.min()) if len(zz) else None
    WL = V.get('weapons', [])
    shots = collections.defaultdict(set)
    for t, i, w in V['shots']:
        if w < len(WL) and WL[w] in RIFLES: shots[t].add(i)
    S = json.load(open(sp)); n_ok = 0
    for s in S:
        cand = shots.get(s['t'], set())
        if s['me']: idx = 0 if 0 in cand else None
        else:
            c = [i for i in cand if i != 0]; idx = c[0] if len(c) == 1 else None
        if idx is None: s['move_dir'] = None; s['jumped'] = None; continue
        vx, vy, yaw = vel(idx, s['t']); s['move_dir'] = classify(s['spd0'], vx, vy, yaw)
        zr = zrange(idx, s['t'], s['t'] + (s['n'] - 1) * 103); s['jumped'] = None if zr is None else bool(zr > 40)
        n_ok += 1
        who = 'me' if s['me'] else 'lob'
        faixa = 'perto' if s['dist'] < 1000 else ('medio' if s['dist'] < 2000 else 'longe')
        for key in ((who, s['move_dir']), (who, s['move_dir'] + '@' + faixa)):
            agg[key]['n'] += 1; agg[key]['kill'] += s['kill']
        if s['jumped'] is not None:
            agg[(who, 'pulo' if s['jumped'] else 'sem_pulo')]['n'] += 1; agg[(who, 'pulo' if s['jumped'] else 'sem_pulo')]['kill'] += s['kill']
    json.dump(S, open(sp, 'w'))
    if os.path.exists(dp):
        Dd = json.load(open(dp))
        for d in Dd:
            if d.get('spd') is None: d['move_dir'] = None; continue
            vx, vy, yaw = vel(0, d['te']); d['move_dir'] = classify(d['spd'], vx, vy, yaw)
            if d.get('won') or d.get('lost'):
                agg[('duelo', d['move_dir'])]['n'] += 1; agg[('duelo', d['move_dir'])]['won'] += bool(d.get('won'))
        json.dump(Dd, open(dp, 'w'))
    print(mid, 'sequencias', len(S), 'classificadas', n_ok)
res = {f'{a}|{b}': dict(c) for (a, b), c in agg.items()}
json.dump(res, open(f'{OUT}/achados_mov.json', 'w'), ensure_ascii=False, indent=1)
for k in sorted(res): print(k, res[k])
