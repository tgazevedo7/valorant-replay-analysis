# Rascunho do relatório: junta os números de todas as partidas em $VRA_OUT/relatorio_rascunho.md.
# As tabelas saem prontas; a interpretação (o que treinar, por quê) fica para quem escreve.
import os, json, statistics as st
OUT = os.path.expanduser(os.environ.get('VRA_OUT', '~/vod-export'))
ids = [d for d in os.listdir(OUT) if os.path.exists(f'{OUT}/{d}/summary.json')]
def load(d, f):
    p = f'{OUT}/{d}/{f}'
    return json.load(open(p)) if os.path.exists(p) else None
M = []
for d in ids:
    s, h, x, x2 = load(d, 'summary.json'), load(d, 'header.json') or {}, load(d, 'extra_an.json'), load(d, 'extra_an2.json')
    me = next((b for b in s['board'] if b.get('me')), {})
    myteam = s['me']['team']; opp = [t for t in s['score'] if t != myteam][0]
    M.append(dict(id=d, s=s, h=h, x=x, x2=x2, me=me, date=h.get('date', ''), map=h.get('map', d),
                  agent=s['me']['agent'], sc=(s['score'][myteam], s['score'][opp])))
M.sort(key=lambda m: m['date'], reverse=True)
L = []
w = sum(1 for m in M if m['sc'][0] > m['sc'][1])
L += [f"# Rascunho do relatório ({len(M)} partidas)", "",
      f"{w} vitórias e {len(M) - w} derrotas, {sum(m['me'].get('k', 0) for m in M)} kills e {sum(m['me'].get('d', 0) for m in M)} mortes.", "",
      "## Partidas", "", "| Data | Mapa | Agente | Placar | K / D | HS seu | HS lobby | Dano/round | Lobby |", "|---|---|---|---|---|---|---|---|---|"]
for m in M:
    g = me_hs = lob = adr = ladr = '—'
    if m['x']:
        gun = m['x']['gun']; k = next(k for k in gun if k.endswith('*'))
        me_hs = f"{gun[k]['hs']}%"; adr = round(gun[k]['adr'])
        oth = [v for kk, v in gun.items() if kk != k and v['hits'] >= 15 and v['hs'] is not None]
        lob = f"{round(st.median(v['hs'] for v in oth), 1)}%" if oth else '—'
        ladr = round(st.median(v['adr'] for kk, v in gun.items() if kk != k))
    L.append(f"| {m['date'][:16]} | {m['map']} | {m['agent']} | {m['sc'][0]}–{m['sc'][1]} | {m['me'].get('k')} / {m['me'].get('d')} | {me_hs} | {lob} | {adr} | {ladr} |")
L += ["", "## Noção de jogo", "", "| Mapa | Mortes | Com trade | Isoladas (≥ 11 m) | 1ª morte | 1ª kill | Trades que deu |", "|---|---|---|---|---|---|---|"]
for m in M:
    ds = m['s']['deaths']
    L.append(f"| {m['map']} | {len(ds)} | {sum(d['traded'] for d in ds)} | {sum(1 for d in ds if d['dmate'] is not None and d['dmate'] >= 11)} | "
             f"{sum(d['first'] for d in ds)} | {m['s']['opening_kills']} | {m['s']['trades_given']} de {m['s']['trade_chances']} |")
L += ["", "## Habilidades (registro do jogo)", ""]
for m in M:
    if not m['x']: continue
    k = next(k for k in m['x']['gun'] if k.endswith('*')); a = m['x']['abilities'].get(k)
    if not a: continue
    ph = [p for p in a['pulls'] if p['enemies']]; uh = [u for u in a['ults'] if u['enemies']]
    L.append(f"- **{m['map']}**: puxão {len(ph)}/{a['E_casts']} pegaram alguém, {len([c for c in a['concs'] if c['enemy']])} tonturas; "
             f"bang {a['Q_casts']}; dash {a['C_dashes']}; ult {len(uh)}/{a['X_uses']} pegaram alguém")
L += ["", "## Na hora da morte", "", "| Mapa | Mortes | Com bang | Com puxão | Com ult pronta | Duelos machucado (vitórias) |", "|---|---|---|---|---|---|"]
for m in M:
    if not m['x']: continue
    md = m['x']['mydeaths']; du = (m['x2'] or {}).get('duel', {})
    L.append(f"| {m['map']} | {len(md)} | {sum(1 for d in md if d['Q'] > 0)} | {sum(1 for d in md if d['E'] > 0)} | {sum(1 for d in md if d['ult'])} | "
             f"{du.get('hurt', 0)} ({du.get('hurt_won', 0)}) |")
# movimento no 1o tiro (seqmove.py) e analises profundas (deep.py)
pm = f'{OUT}/achados_mov.json'
if os.path.exists(pm):
    A = json.load(open(pm)); pc = lambda a, b: f"{round(100 * a / b)}%" if b else '—'
    L += ["", "## Movimento no 1º tiro (direção) e pulo", "",
          "| | Sequências suas (kill) | Lobby (kill) | Longe > 20 m: você / lobby (kill) | Seus duelos (ganhos) |", "|---|---|---|---|---|"]
    for k, lab in (
        ('parado', 'Parado (< 60 u/s)'),
        ('desacelerando', 'Desacelerando (60–150 u/s, preciso)'),
        ('lateral', 'Lateral andando (> 150 u/s, A/D)'),
        ('frente_tras', 'Frente/trás andando (> 150 u/s, W/S)')
    ):
        me, lb, du = A.get(f'me|{k}', {}), A.get(f'lob|{k}', {}), A.get(f'duelo|{k}', {})
        mel, lbl = A.get(f'me|{k}@longe', {}), A.get(f'lob|{k}@longe', {})
        L.append(f"| {lab} | {me.get('n', 0)} ({pc(me.get('kill', 0), me.get('n', 0))}) | {lb.get('n', 0)} ({pc(lb.get('kill', 0), lb.get('n', 0))}) | "
                 f"{mel.get('n', 0)} ({pc(mel.get('kill', 0), mel.get('n', 0))}) / {lbl.get('n', 0)} ({pc(lbl.get('kill', 0), lbl.get('n', 0))}) | "
                 f"{du.get('n', 0)} ({pc(du.get('won', 0), du.get('n', 0))}) |")
    mp, lp = A.get('me|pulo', {}), A.get('lob|pulo', {}); ms, ls = A.get('me|sem_pulo', {}), A.get('lob|sem_pulo', {})
    L.append(f"\nPulo durante a rajada: {mp.get('n', 0)} de {mp.get('n', 0) + ms.get('n', 0)} sequências suas, {lp.get('n', 0)} de {lp.get('n', 0) + ls.get('n', 0)} do lobby.")
pp = f'{OUT}/achados_profundo.json'
if os.path.exists(pp):
    sm = json.load(open(pp))['summary']; ex = sm.get('exposure', {})
    L += ["", "## Puxão, entradas e exposição", "",
          f"- Puxões: {sm['pulls']} (raio medido {sm['pull_radius_m']} m): " + ', '.join(f"{k} {v}" for k, v in sm['pull_cat'].items()) + f"; quem ficou matou alguém do time em {sm['pull_left_killed']}; lugar vazio e você entrou depois: {sm['empty_entered']}.",
          f"- Entradas no bomb: {sm['entries']}; mira passou por {sm['spots_checked']} de {sm['spots_total']} lugares comuns; mortes na entrada {sm['deaths_on_entry']} (fora da mira {sm['death_out_of_view']}, em lugar comum não checado {sm['death_at_unchecked_spot']}, com exposição dupla {sm.get('entry_deaths_double', '—')}).",
          (lambda d, rw: f"- Dash (Hush): usado em {rw.get('C', 0)} de {rw.get('rounds', 0)} rounds, bang em {rw.get('Q', 0)}. Dash sem bang/puxão seu nos 4 s antes: {d.get('seco_n', 0)} (duelo logo depois em {d.get('seco_duelo', 0)}, morreu em 3 s em {d.get('seco_morreu3s', 0)}, matou em {d.get('seco_kill3s', 0)}); depois de bang/puxão: {d.get('com_prep_n', 0)} (morreu {d.get('com_prep_morreu3s', 0)}, matou {d.get('com_prep_kill3s', 0)}).")(sm.get('dash', {}), sm.get('rounds_with', {})),
          f"- Exposição dupla na morte (dois inimigos vivos a menos de 30 m, em direções separadas por mais de 35° e os dois mirando na vítima, até 45°): você {ex.get('me_dupla', 0)} de {ex.get('me_n', 0)}, lobby {ex.get('lob_dupla', 0)} de {ex.get('lob_n', 0)}."]
L += ["", "## O que treinar", "", "_(escrever seguindo a seção Relatório do SKILL.md)_", ""]
open(f'{OUT}/relatorio_rascunho.md', 'w', encoding='utf-8').write('\n'.join(L))
print(f'{OUT}/relatorio_rascunho.md', len(M), 'partidas')
