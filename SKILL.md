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
- `scripts/seqmove.py`: direção do movimento no 1º tiro de cada sequência e de cada duelo seu (parado, lateral A/D,
  frente/trás W/S, pela velocidade exata e pela direção do movimento em relação à mira) e pulo durante a rajada (altura
  variando mais de 40 cm). Grava `move_dir` e `jumped` em `seqs.json`/`mine_duels.json` e o resumo em `achados_mov.json`.
- `scripts/deep.py`: (1) o puxão limpou o lugar? Mede o raio real do puxão (90% dos puxados), separa cada puxão em
  pegou todos / deixou alguém / tinha inimigo e não pegou (provável parede) / lugar vazio, e vê se quem ficou matou
  alguém do time em até 6 s. (2) Entradas no bomb: junta os lugares de onde os defensores mais atiram em cada bomb,
  vê se a mira passou a até 10° de cada um nos 3 s antes de pisar no bomb e de onde veio cada morte na entrada.
  Também mede a exposição dupla na morte (dois inimigos vivos a menos de 30 m, em direções separadas por mais de 35° e os dois com a mira voltada para a vítima, até 45°), sua e do lobby.
  Gera `achados_profundo.json`, momentos "limpa" e "entrada" e os lugares comuns (`spots`) no JSON do replay.
Por lugar a amostra é pequena: diga isso e trate como pista para rever no replay.

## Relatório (diretrizes de coaching)

`scripts/report.py` gera `$VRA_OUT/relatorio_rascunho.md` com os números consolidados. **Não repita o rascunho como lista
de estatísticas.** Transforme os dados num diagnóstico direto, causal e focado em corrigir hábitos dentro do jogo, como
uma análise de VOD.

Antes de redigir o relatório final, leia `references/guia_coaching.md` para calibrar os critérios pela função do
agente, os limiares de mecânica e o formato dos rounds reconstruídos.

### Regras de escrita e tom
1. **Sem papo técnico no meio do texto:** não cite nomes de scripts, detalhes do parser ou frases como "procurei no
   replay e achei". Limitações (como a falta de geometria do mapa) vão num único parágrafo curto no rodapé.
2. **Sem conselho genérico:** nunca "melhore sua mira", "tenha mais noção de jogo" ou "use mais habilidades". Aponte a
   ação mecânica exata (ex.: parar antes do 1º tiro de longe, soltar a bang antes de pegar o duelo, não trocar tiro
   longe do time).
3. **Cruze as causas:** conecte sintomas às causas em vez de descrever tabela por tabela (ex.: headshot baixo + burst de
   longe que mata metade do lobby com a 1ª bala mais perto da cabeça = o tiro sai antes de parar, não falta de mira).
4. **Confirme a hipótese antes de afirmar:** uma causa só entra no texto se os números a sustentam. Se uma hipótese comum
   (abrir no W, pular no tiro, exposição dupla) não aparece nos dados, diga isso em uma frase.
5. **Contexto do agente e da função:** avalie mortes isoladas, aberturas e sobra de kit pela função do agente mais jogado
   e pelo que o kit dele faz. Os critérios por função e os padrões por tipo de habilidade estão no guia; pesquise só o
   detalhe de kit que não estiver lá.
6. **Diga o que NÃO é problema:** um bloco curto com o que já está bom, para o jogador não treinar o que não precisa.

### Estrutura obrigatória
1. **Diagnóstico executivo (3 vícios principais):** os 3 padrões que mais custam rounds, como hábito → impacto nos
   números → custo no placar.
2. **Raio-X da mecânica de tiro:** erro da mira antes do duelo, velocidade e direção no 1º tiro (`move_dir`: parado,
   lateral, frente_tras), pulo (`jumped`) e tap/burst/spray por distância.
3. **Decisão, posicionamento e mapa:** mortes isoladas (≥ 11 m), mortes com o time na frente, exposição dupla, trades,
   pontos críticos por mapa e lado, entradas no bomb.
4. **Uso do kit:** eficiência real das habilidades (puxão que limpa ou deixa inimigo vivo, bang que cega inimigo ou
   aliado/você) contra morte com kit ou ult na mão.
   - Compare o uso das habilidades de mobilidade ou entrada (ex.: dash) com o das de preparação (bang, puxão), por
     rounds em que cada uma foi usada (as cargas são diferentes), e aponte quando o jogador entra de dash antes de
     limpar ou cegar o ângulo (`dash` em `achados_profundo.json`: dash sem bang/puxão seu nos 4 s antes e o que
     aconteceu nos 3 s seguintes).
5. **Reconstrução de 4 rounds emblemáticos:** rounds reais dos JSONs (momentos do replay 2D, `seqs.json`,
   `achados_profundo.json`), narrados cena a cena (posição → utilidade não usada → movimento no 1º tiro → desfecho), com
   mapa, round e tempo para o jogador abrir no replay 2D.
6. **Plano de treino (até 3 prioridades):** em ordem de impacto, com exercício prático (Range, DM ou regra mental) e meta
   numérica para as próximas 5 partidas.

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
e `scripts/header.py`. A função de cada agente está no guia; na dúvida sobre um agente ou mecânica que não esteja
lá, pesquise antes de afirmar.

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
