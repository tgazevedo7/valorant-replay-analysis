#!/bin/bash
# Processa o replay mais antigo ainda não analisado.
#   VRA_PUUID   seu PUUID da Riot (obrigatório)
#   VRA_PARSER  caminho do CliReader do ValorantReplayParser (obrigatório)
#   VRA_DEMOS   pasta dos .vrf (padrão: ~/Demos)
#   VRA_OUT     pasta de saída (padrão: ~/vod-export)
#   VRA_DATA    pasta temporária de trabalho (padrão: ~/vra-data)
#   DELETE=1    apaga o .vrf depois de analisado
# Saída: $VRA_OUT/<id8>/ (resumo, análises, extrato compactado) e $VRA_OUT/replay2d/data/<id8>.json
set -u
W=$(cd "$(dirname "$0")" && pwd)
: "${VRA_PUUID:?defina VRA_PUUID}"; : "${VRA_PARSER:?defina VRA_PARSER}"
DEM=${VRA_DEMOS:-$HOME/Demos}; OUT=${VRA_OUT:-$HOME/vod-export}; DATA_ROOT=${VRA_DATA:-$HOME/vra-data}; EXP=$DATA_ROOT/exp
export VRA_PUUID VRA_OUT=$OUT VRA_DATA=$DATA_ROOT
mkdir -p "$OUT/_pendentes" "$EXP"
for f in $(ls -tr "$DEM"/*.vrf "$OUT"/_pendentes/*.vrf 2>/dev/null); do
  id=$(basename "$f" .vrf); s=${id:0:8}
  [ -f "$OUT/$s/summary.json" ] && { [ "${DELETE:-0}" = 1 ] && rm -f "$f"; continue; }
  D=$DATA_ROOT/$s; mkdir -p "$D"
  python3 "$W/header.py" "$f" "$D/header.json"
  if ! "$VRA_PARSER" export "$f" --output "$EXP/$s" > "$D/parse.log" 2>&1; then
    echo "NAO SUPORTADO: $s (patch $(python3 -c "import json;print(json.load(open('$D/header.json')).get('patch'))")). Espere o parser atualizar."
    [ "$(dirname "$f")" = "$DEM" ] && cp -n "$f" "$OUT/_pendentes/"; rm -rf "$EXP/$s"; continue
  fi
  python3 "$W/pipeline.py" "$EXP/$s" "$D" >/dev/null \
    && python3 "$W/blinds.py" "$EXP/$s" "$D" >/dev/null \
    && python3 "$W/abil_all.py" "$EXP/$s" "$D" >/dev/null \
    && python3 "$W/extra.py" "$EXP/$s/events.ndjson" "$D/extra.ndjson.gz" >/dev/null \
    && cp "$EXP/$s/manifest.json" "$D/"
  rm -rf "$EXP/$s"
  export DATA=$D
  python3 "$W/analyze.py" >/dev/null && python3 "$W/abil.py" >/dev/null && python3 "$W/dash.py" >/dev/null \
    && python3 "$W/blindan.py" >/dev/null && python3 "$W/spray.py" >/dev/null \
    && python3 "$W/newan.py" >/dev/null && python3 "$W/newan2.py" >/dev/null
  mkdir -p "$OUT/replay2d/data" && python3 "$W/gen2d.py" "$OUT/replay2d/data/$s.json" >/dev/null && python3 "$W/traj.py" "$D" "$OUT/replay2d/data/$s.json" && python3 "$W/mkindex.py" >/dev/null
  mkdir -p "$OUT/$s"
  for x in summary.json abil.json blindstats.json mine_duels.json seqs.json header.json meta.json deaths.png extra_an.json extra_an2.json extra.ndjson.gz abil_all.json blinds.json manifest.json; do
    [ -f "$D/$x" ] && cp "$D/$x" "$OUT/$s/"
  done
  python3 "$W/places.py" >/dev/null && python3 "$W/bang3d.py" >/dev/null && python3 "$W/deep.py" >/dev/null && python3 "$W/seqmove.py" >/dev/null || echo "aviso: places/bang3d/deep/seqmove falhou"
  rm -rf "$D"; [ "${DELETE:-0}" = 1 ] && rm -f "$f"
  echo "OK $s"; echo "RESTAM $(ls "$DEM"/*.vrf 2>/dev/null | wc -l) replays na pasta"; exit 0
done
echo "NADA PARA PROCESSAR"
