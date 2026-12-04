# Guia de coaching: critérios por função e limiares

Leia antes de redigir o relatório. Serve para (1) mudar o que conta como erro conforme a função do agente,
(2) não confundir um número normal com problema e (3) manter o mesmo nível de detalhe em todo relatório.

Unidades do replay: 100 u = 1 m. Velocidade em u/s (100 u/s = 1 m/s).

## 1. Função de cada agente

Se o jogador alternou de função no período, separe o diagnóstico por função. Não some as mortes de Cypher
com as de Hush para calcular "mortes isoladas".

| Função | Agentes (nome interno) |
|---|---|
| Duelista | Jett (Wushu), Phoenix, Reyna (Vampire), Raze (Clay), Neon (Sprinter), Yoru (Stealth), Iso (Sequoia), Waylay (Terra), Hush (Paprika) |
| Iniciador | Sova (Hunter), Breach, Skye (Guide), KAY/O (Grenadier), Fade (BountyHunter), Gekko (AggroBot), Tejo (Cashew) |
| Controlador | Brimstone (Sarge), Omen (Wraith), Viper (Pandemic), Astra (Rift), Harbor (Mage), Clove (Smonk), Miks (Iris) |
| Sentinela | Sage (Thorne), Cypher (Gumshoe), Killjoy, Chamber (Deadeye), Deadlock (Cable), Vyse (Nox), Veto (Pine) |

Agente novo que não está aqui: pesquise a função antes de aplicar os critérios.

## 2. O que cobrar de cada função

### Duelista
- **Criar espaço com utilidade antes do duelo.** O erro típico é dar o dash/satchel seco, sem bang ou puxão
  nos 4 s anteriores. Meça: % de entradas com utilidade de preparação antes.
- **Primeira troca com aliado perto para o trade.** Morrer primeiro é aceitável para um duelista se houver
  trade. A morte de entrada **sem** trade e com aliado a mais de 10 m é o erro.
- **Kit sobrando na morte.** Duelista morrer com bang, puxão e ult na mão é o padrão mais caro. Compare com
  o lobby.
- Não cobre do duelista: morrer cedo no round, nem ser o primeiro a entrar no bomb.

### Iniciador
- **Utilidade que vira kill.** Inimigo cego, revelado, preso ou atordoado que morre para o time em até ~4 s.
  Para revelação (Sova, Fade), use o evento correspondente se o replay tiver; procure com `scripts/catalog.py`
  em vez de supor.
- **Tempo com a entrada do duelista.** A bang tem que estourar no instante em que o aliado entra, não 3 s
  antes. Bang que cega aliado é erro sério, e o replay mede isso direto (seção 4).
- **Sobreviver ao início do round.** Iniciador morto nos primeiros 20–30 s do ataque leva a utilidade junto.
  Morrer cedo é mais grave para ele do que para o duelista.
- Não cobre do iniciador: poucas kills de entrada.

### Controlador
- **Smoke no bolso ao morrer.** Morrer cedo e isolado com smoke disponível custa o round inteiro. Exceções:
  Clove pode soltar smokes depois de morrer (não conte como sobra), e smokes que recarregam (Omen) pesam
  menos que as que não voltam.
- **Tempo de vida até o pós-plant.** O controlador vivo no pós-plant é o que segura o defuse. Meça em que
  segundo do round ele morre e quantas vezes estava vivo no plant.
- **Distância do time.** Controlador deve estar perto da execução. Morte isolada pesa como no duelista.
- Não cobre do controlador: kills baixas ou poucos duelos ganhos, se as smokes saíram no tempo.

### Sentinela
- **Longe do time é esperado.** Na defesa, ancorar o bomb sozinho; no ataque, segurar flanco ou fazer lurk.
  Não marque essas mortes como "isoladas ruins" pela distância apenas.
- **O erro real** é: morrer com cargas de setup (armadilha, câmera, torreta) ainda na mão e sem ter
  detectado/atrasado inimigos antes (assistências ou dano/efeito registrado), ou abandonar o bomb sem sinal de
  rotação dos inimigos.
- Sentinela que morre segurando o flanco depois de atrasar 2+ inimigos fez o trabalho dele.
- Para o ataque, a referência é o setup de flanco estar armado antes do execute.

## 3. Limiares de mecânica (Diamante/Ascendente)

### Erro da mira antes do duelo (300 ms antes do 1º tiro)
| Erro total | Leitura |
|---|---|
| ≤ 3° | Pré-mira cravada |
| 3°–8° | Ajuste curto |
| > 8° | Mira longe do pixel (compare erro horizontal vs. vertical: quase sempre o desvio é lateral, não de altura) |

### Velocidade no primeiro tiro
A precisão total do primeiro tiro vale abaixo de **27,5% da velocidade de corrida da arma** (zona morta). Com
rifle (5,4 m/s) isso dá **~150 u/s**; SMGs e pistolas correm a ~5,73 m/s, o que dá ~158 u/s. Snipers correm
mais devagar, então o limite é um pouco menor. Correndo com rifle, o personagem passa de 500 u/s.

| Velocidade | Leitura | Tratar como |
|---|---|---|
| < 60 u/s | Parado de fato | Ideal |
| 60–150 u/s | Desacelerando, mas dentro da zona morta (rifle) | **Não é erro**: o tiro sai com precisão total |
| > 150 u/s | Fora da zona morta | Erro em qualquer distância |
| > 150 u/s e alvo a > 20 m | Fora da zona morta, de longe | Erro mecânico grave |

Andar com Shift fica acima da zona morta: andar devagar não é parar. Os scripts usam os mesmos cortes: o
`analyze.py` chama de "andando" acima de 150 u/s, e o `seqmove.py` (`move_dir`) separa `parado` (< 60),
`desacelerando` (60–150, tiro preciso) e `lateral` / `frente_tras` (≥ 150, andando de verdade). Só chame de
"atirou andando" as duas últimas.

### Distância e trade
- **Trocável:** aliado vivo a até 10 m, com linha de visão para onde você morreu.
- **Trade difícil:** 11–20 m (o script conta como "chance de trade" até 20 m).
- **Isolado:** mais de 20 m, ou nenhum aliado vivo.
- **Trade:** o assassino morre em até 3 s.

Nota dos scripts: nas tabelas geradas pelo pipeline, "Isoladas (≥ 11 m)" agrupa tudo a partir de 11 m (onde o
trade já fica difícil); acima de 20 m é isolamento total.

### Rajada por distância
| Distância | Esperado |
|---|---|
| < 10 m | Spray controlado funciona |
| 10–20 m | Burst de 3–4 balas ou spray curto |
| > 20 m | Tap ou burst de 2 balas, totalmente parado |

Compare sempre com o lobby antes de chamar algo de problema. Se o jogador estiver acima do lobby numa faixa,
diga que ali está bom.

## 4. Padrões por tipo de habilidade

Use isto para julgar o uso sem pesquisar cada habilidade. Para o detalhe de um kit específico (alcance, tempo,
cargas), aí sim pesquise.

- **Bangs / flashes.** O jogo não tem um ângulo fixo: quem vira mais de ~90° para longe da bang antes de ela
  estourar evita a cegueira, e na visão periférica a cegueira é parcial e mais curta. Por isso, **não deduza a
  cegueira pelo ângulo**: leia do replay (`BlindManagerComponent`; `blindan.py` conta como cegueira real
  `InitialDuration` ≥ 0,5 s). O ângulo serve só para descrever o porquê ("olhando pra ela" = até ~50° do centro
  da tela). Bang que cega aliado ou o próprio jogador é erro; conte separado.
- **Deslocamento ou controle (puxão, stun, Seize, tontura).** O valor está no que vem depois: a entrada ou o
  tiro em até 3–4 s. Puxão sem ninguém dentro, ou que pega alguém sem entrada logo em seguida, é desperdício.
  Algumas habilidades têm efeito extra em parede ou quina (o puxão do Hush atordoa quem bate em parede, caixa
  ou outro jogador); confira o kit antes de cobrar isso de outra.
- **Mobilidade (dash, satchel, slide).** Em agentes com bang, smoke ou stun própria (Hush, Jett, Neon), vem depois
  da utilidade de preparação, nunca antes. Em entrada explosiva (Raze, Waylay), exige utilidade do iniciador do
  time logo antes. Exceções: rotação
  no começo do round e fuga. Dash seco seguido de morte em até 3 s é o padrão a medir.
- **Recon / revelação.** Vale quando o time age na informação: kill no revelado ou mudança de rota em seguida.
- **Smokes.** Medir se saíram antes da entrada do time e se sobraram na morte (seção 2).
- **Setup de sentinela.** Medir se estava armado no momento da morte e se detectou alguém antes.

Mapeamento no replay (Hush): bang = `Paprika_Q_RedirectFlash`, puxão = `ContinuousPull`, dash = `PullDash`,
ult = `Paprika_Levitate_DOME`, tontura = `FXC_Global_ConcussedWavy` (quem causou em `FXC.EffectContext`).

## 5. Exemplo padrão-ouro: round para rever

Todo round indicado para rever segue este formato e este nível de detalhe:

> **Corrode 04/12, round 7 (ataque, 0:02 a 0:06).** Aos 2 s a sua bang vai de A Yard para A Lobby e cega o
> Jett inimigo, mas também o Omen e a Fade do seu time. Você segue sozinho, com o aliado mais perto a 12 m, e
> aos 6 s perde o duelo para o Chamber em A Lobby com a mira a 21° dele. Morreu com puxão e ult na mão, com o
> time 5 contra 3, sem trade. Filtro: Suas habilidades.

O que o exemplo tem e todo round deve ter:
1. Mapa, data (e hora, se houver duas partidas no mesmo mapa e dia), número do round, lado, local e a janela
   de tempo no relógio do round.
2. A sequência em segundos exatos: utilidade, quem ela pegou (inimigos **e** aliados), o duelo.
3. Os números que explicam o erro: distância do aliado mais perto, erro da mira em graus, velocidade se o tiro
   saiu andando.
4. O contexto: situação numérica (5 contra 3), kit na mão ao morrer, se houve trade.
5. O filtro do Replay 2D que mostra o momento, com o nome exato do viewer (Suas habilidades, Bang em você,
   Atirou andando, Puxão: limpou?, Morreu com kit).

Escolha rounds que mostrem os padrões do diagnóstico, um por padrão, e não só as piores mortes.
