---
name: valorant-replay-analysis
description: Analisa partidas de Valorant a partir dos arquivos de replay (.vrf) com o ValorantReplayParser - mira, duelos, trades, habilidades, headshot, utilidade na mão, ult, economia - e gera relatório e replay 2D. Use quando pedirem para analisar replays, VODs ou partidas de Valorant.
---

# Análise de replays de Valorant

Lê os replays nativos do Valorant (`%LOCALAPPDATA%\VALORANT\Saved\Demos\*.vrf`) com o
[ValorantReplayParser](https://github.com/michel-giehl/ValorantReplayParser) e transforma em análises do
jogador e num replay 2D com minimapa. Não precisa gravar vídeo.

## Antes de começar

1. **Parser.** Precisa de um build do `CliReader` (C#/.NET 10). No Windows:
   `git clone https://github.com/michel-giehl/ValorantReplayParser`, depois
   `dotnet publish src/CliReader -c Release -r linux-x64 --self-contained` (para rodar numa VM Linux) ou `-r win-x64`.
   Se o SDK instalado não bater com o `global.json`, troque `"latestPatch"` por `"latestFeature"` nele.
2. **Variáveis:**
   - `VRA_PUUID` (obrigatória): o PUUID da Riot do jogador. É ele que identifica "você" em todas as análises.
     Se o usuário não souber, ache no `events.ndjson` (campo `Subject` do `BombPlayerState`) e confirme pelo agente que ele jogou.
   - `VRA_PARSER` (obrigatória): caminho do `CliReader`.
   - `VRA_DEMOS` (pasta dos .vrf), `VRA_OUT` (saída, padrão `~/vod-export`), `VRA_DATA` (temporária).
3. **Minimapas e ícones:** `python3 scripts/fetch_assets.py` baixa da valorant-api.com para `$VRA_OUT/replay2d/`.
   São arte da Riot: não publique nem commite.
4. Python 3 com `numpy`, `matplotlib` e, de preferência, `Pillow`.

## Processar replays

- `scripts/process_one.sh` processa **um** replay por vez (o mais antigo ainda não analisado). Cada um leva
  1 a 2 minutos e precisa de uns 5 GB livres enquanto roda (o export em JSON é grande e é apagado no fim).
  Rode em primeiro plano, uma chamada por replay, até aparecer `NADA PARA PROCESSAR`.
- `DELETE=1` apaga o .vrf depois de analisado. **Pergunte ao usuário antes** de apagar qualquer replay.
- "NAO SUPORTADO" = patch novo que o parser ainda não suporta. A Riot criptografa os replays com chave por
  patch; espere o autor do parser publicar o suporte e refaça o build. Não tente descobrir a chave por conta
  própria: isso contorna a proteção da Riot.
- Replays somem no patch seguinte ou em 21 dias: processe logo.

Saída por partida em `$VRA_OUT/<id8>/`: `summary.json` (placar, mira, duelos, mortes, trades), `extra_an.json`
(habilidades confirmadas, headshot, dano, passos, utilidade na morte, ult, lobby), `extra_an2.json` (vida no
duelo, recargas, economia, crosshair), `seqs.json` (tap/burst/spray), `extra.ndjson.gz` (extrato compactado dos
eventos, para novas análises sem o replay; guarda a posição dos projéteis em voo). `scripts/agg_new.py` junta todas
as partidas em `achados_extra.json`.

O `process_one.sh` também roda, no fim de cada replay:
- `scripts/traj.py`: trajetória 3D de cada projétil (bang, puxão, flecha, granada...) com quem lançou, o ponto em
  que a bang/puxão do Hush mudou de direção e os momentos "Suas habilidades" (de onde → para onde e o resultado).
- `scripts/places.py`: tudo por mapa, lado (ataque/defesa) e lugar (callouts da valorant-api): tempo vivo, kills,
  mortes, duelos, mortes isoladas e com trade, e cada habilidade sua com de onde, para onde e o que pegou.
  Gera `achados_lugares.json` e `replay2d/lugares.json`.
- `scripts/bang3d.py`: para cada bang, quem estava a menos de 15 m do estouro, se estava olhando para ela (ângulo
  da mira) e a altura do estouro em relação a cada um. Gera `bang3d.json`.
- `scripts/deep.py`: (1) o puxão limpou o lugar? Mede o raio real do puxão (90% dos puxados), separa cada puxão em
  pegou todos / deixou alguém / tinha inimigo e não pegou (provável parede) / lugar vazio, e vê se quem ficou matou
  alguém do time em até 6 s. (2) Entradas no bomb: junta os lugares de onde os defensores mais atiram em cada bomb,
  vê se a mira passou a até 10° de cada um nos 3 s antes de pisar no bomb e de onde veio cada morte na entrada.
  Gera `achados_profundo.json`, momentos "limpa" e "entrada" e os lugares comuns (`spots`) no JSON do replay.
Por lugar a amostra é pequena: diga isso e trate como pista para rever no replay.

## Relatório

`scripts/report.py` gera `$VRA_OUT/relatorio_rascunho.md` com as tabelas de todas as partidas (placar, K/D,
headshot, dano, noção de jogo, habilidades, situação na hora da morte). Use os números dele em vez de digitar à
mão, e escreva a interpretação por cima. Escreva para o jogador, em linguagem simples, comparando com o resto do lobby (mediana dos outros 9). Seções
que funcionaram bem: resumo com 3 padrões, tabela de partidas, mira antes do duelo, atirar em movimento,
tap/burst/spray, noção de jogo (mortes isoladas, trades), habilidades por agente, headshot, utilidade na mão ao
morrer, ult parada, "o que treinar" (3 itens, em ordem de impacto) e rounds para rever. Diga quando um ponto
**não** é problema (passos, recargas, economia costumam não ser).

## Replay 2D

`viewer/index.html` lê `index.json` (gerado por `scripts/mkindex.py`), `icons.json` e `data/<id8>.json`.
Publique a pasta `$VRA_OUT/replay2d/` como artifact de página (hand-built HTML). Tem minimapa oficial,
retrato e arma de cada jogador, habilidades com dono exato, bangs, puxão/tontura/ult, momentos clicáveis
(mortes, kills, atirou andando, bang em você, stuns e ults, suas habilidades, morreu com kit), zoom e velocidade.
Cada habilidade que voa mostra o caminho real (com quique), e o painel "Por lugar" pinta no mapa kills/mortes de
cada callout somando as partidas daquele mapa. O botão **3D** abre uma vista girável (three.js via jsDelivr) com o
minimapa como chão, os jogadores na altura real e as trajetórias no ar; sem paredes, porque o replay não traz a
geometria do mapa. A altura dos jogadores vem de `posz` (gerado pelo `gen2d.py`).
Stuns e ults: quem foi pego (tonto, míope, suprimido, surdo, lento, preso, revelado, levantado, derrubado) vem do
registro do jogo, com linha até quem causou. As áreas desenhadas (cone do Rolling Thunder, trajetória da Paranoia,
Seize, rastro do Fault Line) usam a posição real, mas forma e tamanho vêm dos guias e são aproximados; o replay
não guarda a geometria das habilidades.

## O que o replay tem (e onde)

- Movimento a 128 Hz de todos: posição, yaw/pitch, velocidade (`movement.ndjson`).
- `valorant_shot_received`: cada tiro com a arma. `MulticastNotifyDamage_Point`: cada bala que acertou, com
  `RegionalDamage` (cabeça/corpo/perna), `IsWallPenetration`, dano e vida depois.
- `Bomb_CombatReportComponent`: relatório de combate por round. `BombPlayerState`: `Subject` (PUUID),
  `CompetitiveTier` (20 = Diamante 3), `CrosshairSettings`, `NumUltimatePoints`.
- `NetMulticastApplyForceModule`: força aplicada em cada personagem (puxão do Hush =
  `ContinuousPull`, ult = `Paprika_Levitate_DOME`, dash = `PullDash`). Efeito `FXC_Global_ConcussedWavy` =
  tontura, com quem causou em `FXC.EffectContext`. `BlindManagerComponent` e `valorant_flash_*` = cegueira.
- `EquipmentChargeComponent` / `SignatureAbilityResourceComponent`: cargas de habilidade a cada instante.
- `valorant_footstep_received`: cada passo correndo. `Comp_BombEvents`: plant, defuse, quem carregava a spike.
- `Instigator` nos objetos de habilidade: quem lançou (resolve dois jogadores com o mesmo agente).
- `scripts/catalog.py` lista todos os tipos de evento de um export, para explorar o que mais existe.

Nomes internos dos agentes (ex.: Paprika = Hush, Smonk = Clove, Wushu = Jett) e mapas (Triad = Haven,
Duality = Bind, Juliett = Sunset, Infinity = Abyss, Rook = Corrode, Plummet = Summit) estão em `scripts/lib2.py`
e `scripts/header.py`. Na dúvida sobre um agente ou mecânica, pesquise antes de afirmar.

## Cuidados com os números

- **Rounds por partida:** use os rounds jogados (fases de ação), não a soma do placar. Uma rendição soma rounds no
  placar que não foram jogados e não têm dados.
- **Jogador sem dono no relatório de combate:** às vezes um jogador não tem `OwnerExclusivePlayerInfo` e as kills
  dele somem. `lib2.py` liga por eliminação quando sobra exatamente um controlador e um jogador. Confira sempre que
  o total de kills bate com o de mortes; o evento `MulticastNotifyKilledEnemy` é a referência.
- Compare com o lobby pela mediana e diga o tamanho da amostra quando ela for pequena.

## Patch novo

Se o usuário quiser ser avisado de suporte novo no parser, crie uma tarefa agendada diária que olha o repositório
do ValorantReplayParser (pastas `VersionedTransforms` e o README) e avisa com os comandos `git pull` e
`dotnet publish`. A tarefa só avisa: não mexe no repositório.

## Limites

Sem a geometria do mapa não dá para saber o instante exato em que o inimigo apareceu na tela, nem se havia parede entre a bang e quem não ficou cego. Não extraia a geometria dos arquivos do jogo. Trade = assassino
morre em até 3 s. O replay não tem voz.
