# valorant-replay-analysis

Análise de partidas de Valorant direto dos arquivos de replay (`.vrf`), sem gravar vídeo. Usa o
[ValorantReplayParser](https://github.com/michel-giehl/ValorantReplayParser) para ler o replay e scripts em
Python para medir:

- mira antes do duelo e se o tiro saiu parado ou andando;
- tap, burst e spray;
- mortes isoladas e trades;
- habilidades confirmadas pelo próprio jogo (puxão, tontura, ult, cegueira), com quem lançou;
- headshot e dano por bala, utilidade na mão ao morrer, ult parada;
- vida no início do duelo, recargas, economia, passos, rank e crosshair do lobby.
- tudo por lugar do mapa e lado (ataque/defesa), trajetória 3D das habilidades e se o inimigo olhava para a bang.

Também gera um **replay 2D** em HTML com minimapa, habilidades com trajetória, momentos clicáveis, painel por lugar e vista 3D.

Também funciona como **skill do Claude** (`SKILL.md`).

## Uso rápido

```bash
export VRA_PUUID=<seu PUUID da Riot>
export VRA_PARSER=/caminho/CliReader
export VRA_DEMOS=/caminho/VALORANT/Saved/Demos
python3 scripts/fetch_assets.py        # minimapas e ícones (valorant-api.com)
bash scripts/process_one.sh            # repita até "NADA PARA PROCESSAR"
python3 scripts/agg_new.py             # resumo de todas as partidas
python3 scripts/report.py              # rascunho do relatório com as tabelas
cp viewer/index.html "$VRA_OUT/replay2d/" && python3 -m http.server -d "$VRA_OUT/replay2d"
```

Detalhes, o que existe dentro do replay e limitações: [SKILL.md](SKILL.md).

## Avisos

- Os replays expiram no patch seguinte ou em 21 dias.
- A Riot muda a criptografia dos replays a cada patch; o parser só funciona depois que o autor dele publica o
  suporte. Este projeto não contorna essa proteção.
- Minimapas, retratos e ícones são propriedade da Riot Games e são baixados localmente, não distribuídos aqui.
- Projeto de fã, sem ligação com a Riot Games.

## Licença

MIT. O ValorantReplayParser tem licença própria.
