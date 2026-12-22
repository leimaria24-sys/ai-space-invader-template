# <img src="assets/logo.svg" alt="logo" width="96" height="96" align="middle"> Space Invaders — Agente heurístico com parâmetros otimizados

> **Projeto 2 — Fundamentos de Aprendizagem Automática (2026/2027)**
> Agente para o Space Invaders que combina regras por prioridades (fugir, disparar, reposicionar) com parâmetros afinados por um algoritmo evolutivo, avaliado contra um agente aleatório e um agente scripted em 20 seeds de teste.

Este README segue as 6 secções pedidas no enunciado. As duas secções do template (*Group Identification* e *Agent Architecture*) estão integradas nas secções 1 e 3.

| Secção | Conteúdo |
|---|---|
| [1. Identification](#1-identification-group-identification) | grupo, cadeira, data, tema |
| [2. Problem](#2-problem) | o jogo, as observações, o objetivo |
| [3. Approach](#3-approach-agent-architecture) | arquitetura do agente, parâmetros e otimização |
| [4. Methodology](#4-methodology) | métricas, baselines, seeds, spread, leakage, reprodutibilidade |
| [5. Evaluation and conclusion](#5-evaluation-and-conclusion) | resultados, figuras, análise, limitações |
| [6. Issues](#6-issues) | observações sobre o template |
| [Run Instructions](#run-instructions) | como reproduzir tudo |

---

## 1. Identification (Group Identification)

| Number | Name | E-mail |
|---|---|---|
| [114098] | Maria Lei | marialei@ua.pt |
| [113498] | Sebastião Filipe | sebastiaofilipe04@ua.pt |

- **Course and academic year:** Fundamentos de Aprendizagem Automática, 2026/2027
- **Date:** 18/12/2026
- **Topic:** Space Invaders (tema 2), fork de [`detiuaveiro/ai-space-invader-template`](https://github.com/detiuaveiro/ai-space-invader-template)
- **Project in one line:** agente heurístico com 4 parâmetros otimizados por um algoritmo evolutivo, que obtém 2327,5 ± 88,3 pontos nas seeds de teste, contra 207,0 do agente aleatório e 367,5 do agente scripted.

---

## 2. Problem

### 2.1 O jogo
O jogo decorre numa grelha de 11 × 11. A nave está sempre na linha de baixo (y = 0) e, em cada ação, move-se uma casa para West ou East, ou dispara um laser (cooldown de 0,5 s). As regras que importam para o agente são:
- um alien **em mergulho** que toque na nave custa uma vida e repõe o score no último checkpoint;
- um alien em mergulho que chegue ao fundo custa 10 pontos (nunca abaixo do checkpoint);
- limpar uma onda dá 100 pontos, cria um checkpoint e começa uma onda mais difícil;
- a dificuldade cresce com a onda e com o score: os mergulhos ficam mais rápidos e mais frequentes, até 3 aliens a mergulhar ao mesmo tempo, e a partir da onda 3 a formação passa a ter 15 aliens.

O jogo só acaba quando se perdem as 3 vidas.

### 2.2 Observações e ações
A cada frame (30 fps), o servidor envia ao agente um estado com:
- `player_x` — posição horizontal da nave (0 a 10);
- `aliens` — para cada alien: posição `x`, `y`, se está a mergulhar (`is_diving`) e se está vivo (`active`);
- `lasers`, `score`, `lives`, `wave`, `game_over`;
- `valid_actions` — as ações permitidas nesse momento (por exemplo, `shoot` não aparece durante o cooldown).

O agente responde com uma de quatro ações: `move WEST`, `move EAST`, `shoot` ou nada (`None`).

### 2.3 Objetivo
Maximizar o **score** e as **ondas limpas**, minimizando as **vidas perdidas**.

### 2.4 Justificação do tema
O problema, as observações e as métricas estão bem definidos e o jogo é reprodutível com uma seed. Isto permitiu-nos concentrar o trabalho na conceção do agente e numa avaliação rigorosa e reprodutível.

---

## 3. Approach (Agent Architecture)

### 3.1 Overview
- **Tipo de agente:** híbrido — **reativo com parâmetros aprendidos**. Em cada frame decide apenas a partir do estado atual, com regras por prioridades; os parâmetros dessas regras são afinados automaticamente por otimização evolutiva nas seeds de treino.
- **Porquê esta abordagem:** é rápida o suficiente para decidir em cada frame (~33 ms a 30 fps), é interpretável (conseguimos explicar cada ação) e era viável no tempo do projeto. Reinforcement learning exigiria muito treino num jogo que corre em tempo real; imitation learning exigiria jogos gravados de um bom jogador; procura/planeamento não cabe nos ~33 ms por decisão.
- **Ponto de partida:** os primeiros testes mostraram que o agente scripted (que persegue os aliens sem fugir) fazia mais pontos do que o aleatório mas morria mais cedo. A ideia central do nosso agente é juntar a **fuga** ao ataque e deixar a otimização decidir os compromissos entre os dois.

```mermaid
flowchart LR
    S["Estado do jogo<br/>player_x, aliens, valid_actions"] --> F["Features<br/>alvo escolhido<br/>aliens perigosos"]
    F --> D{"Decisão por prioridades"}
    D -->|"1. perigo"| A1["Fugir: WEST / EAST"]
    D -->|"2. alvo alinhado"| A2["Disparar: shoot"]
    D -->|"3. caso contrário"| A3["Andar para o alvo"]
    P["Parâmetros θ<br/>dist_perigo, altura_perigo,<br/>peso_altura, margem_tiro"] -.-> F
    P -.-> D
    O["Otimização evolutiva<br/>nas seeds de treino 0–19"] -. ajusta θ .-> P
```

*Figura 1 — Arquitetura do agente heurístico (`agents/heuristic_agent.py`). Em cada frame, o estado é convertido em features (alvo e aliens perigosos), que alimentam uma decisão por prioridades: fugir, disparar ou reposicionar. Os parâmetros θ são afinados fora do jogo por otimização evolutiva nas seeds de treino.*

### 3.2 Perception
- **Campos do estado usados:** `player_x`, `aliens` (`x`, `y`, `is_diving`, `active`) e `valid_actions`.
- **Features derivadas:**
  - **alvo** — o alien vivo que minimiza `|x_alien − player_x| + peso_altura · y_alien`. Com `peso_altura = 0` é o mais próximo na horizontal; valores maiores preferem aliens mais baixos, que são os próximos a mergulhar;
  - **aliens perigosos** — aliens vivos em mergulho que já estão abaixo de `altura_perigo` e a menos de `dist_perigo` casas na horizontal.

### 3.3 Decision Making
- **Algoritmo:** regras por prioridades, com 4 parâmetros afinados por otimização evolutiva.
- **Prioridades quando os objetivos entram em conflito:**
  1. **fugir** de aliens perigosos, porque só os aliens em mergulho tiram vidas;
  2. **disparar**, se o alvo estiver alinhado;
  3. **reposicionar**, andando em direção ao alvo.

### 3.4 Actions
- Se houver perigo, o agente testa `move WEST` e `move EAST` (só os que estão em `valid_actions`) e escolhe o que deixa a nave mais longe do alien perigoso mais próximo.
- Sem perigo: `shoot` se `|dx| ≤ margem_tiro` e o disparo estiver disponível; senão `move` na direção do alvo; se nenhuma ação fizer sentido, não faz nada.

### 3.5 Parameters and Training

| Parâmetro | Significado | Search space | Inicial | Otimizado |
|---|---|---|---|---|
| `dist_perigo` | distância horizontal a partir da qual um alien em mergulho é perigoso | [0,5; 4,0] | 1,5 | **1,35** |
| `altura_perigo` | altura abaixo da qual um alien em mergulho é perigoso | [1; 8] | 4,0 | **1,43** |
| `peso_altura` | peso da altura na escolha do alvo | [0,0; 2,0] | 0,0 | **1,07** |
| `margem_tiro` | diferença máxima em x para disparar | {0,5; 0,75; 1,0} | 0,5 | **1,0** |

- **Valores iniciais:** escolhidos à mão. Com eles, e sem aliens em mergulho, o agente comporta-se exatamente como o scripted; a única diferença é a fuga.
- **Método de otimização** (`otimizar.py`): algoritmo evolutivo com elitismo. População de 8, 8 gerações; os 2 melhores passam para a geração seguinte e os outros 6 são mutações gaussianas deles (desvio de 15% do intervalo de cada parâmetro; `margem_tiro` muda com probabilidade 0,2). A população inicial inclui os valores iniciais e 7 conjuntos aleatórios.
- **Fitness:** score médio nas 20 seeds de treino (0–19).
- **Seeds:** treino 0–19 (afinação); teste 100–119 (só avaliação final). O próprio otimizador usa a seed 42, por isso a otimização é reprodutível.
- **Resultado:** fitness de treino de 574 (valores iniciais) para 2365 (otimizados), estável a partir da geração 3 (Figura 4). Os parâmetros finais estão em `resultados/melhores_params.json`.
- **Interpretação:** a otimização encontrou uma estratégia que não tínhamos previsto — fugir só no último momento, atacar primeiro os aliens mais baixos e disparar com mais tolerância.

---

## 4. Methodology

### 4.1 Agentes comparados
| Agente | Ficheiro | Papel |
|---|---|---|
| dummy | `agents/dummy_agent.py` (template) | **baseline trivial**: escolhe ao acaso entre as ações válidas e "nada" |
| scripted | `agents/scripted_agent.py` | **baseline simples**: vai para debaixo do alien mais próximo e dispara, sem fugir |
| heurístico (inicial) | `agents/heuristic_agent.py` | o nosso agente com os parâmetros escolhidos à mão |
| heurístico (otimizado) | `agents/heuristic_agent.py --otimizado` | o nosso agente com os parâmetros otimizados |

Os agentes 3 e 4 permitem medir separadamente o efeito da regra de fuga (scripted → inicial) e o efeito da otimização (inicial → otimizado).

### 4.2 Métricas
- **Game score** — é o objetivo do próprio jogo; junta aliens abatidos, o bónus de 100 pontos por onda e as penalizações.
- **Waves cleared** (`wave − 1` no fim do jogo) — mede até onde o agente progride; como a dificuldade aumenta em cada onda, mais ondas significa sobreviver a condições mais difíceis.
- **Lives lost** (`3 − lives` no fim do jogo) — mede a segurança do agente; o score sozinho esconde comportamentos arriscados, porque volta ao checkpoint quando se perde uma vida.
- **Passos sobrevividos** (métrica auxiliar) — número de estados até ao fim do jogo.

### 4.3 Protocolo de avaliação
- **Limite de 3000 estados por jogo** (100 s a 30 fps). O jogo termina no `game_over` ou no limite. Sem ele, *lives lost* seria sempre 3, porque o jogo só acaba quando se perdem as 3 vidas.
- **Seeds:** treino 0–19, teste 100–119, sem sobreposição. Em cada jogo, o servidor e o agente usam a mesma seed. Todos os agentes jogam as mesmas 20 seeds de teste.
- **Spread:** reportamos média ± desvio padrão amostral (`ddof = 1`) e mínimo/máximo nas 20 seeds, e mostramos a distribuição completa em boxplots (Figura 3).
- **FPS:** todas as experiências usam `--fps 30` (o valor por omissão). Testámos `--fps 300` para acelerar, mas os resultados mudaram (dummy, seed 42: 110 pontos e 3 vidas perdidas a 30 fps; 80 pontos e 0 vidas perdidas a 300 fps), porque a duração do jogo e a frequência de decisão dependem da taxa de frames.
- **Paralelismo:** como o jogo corre em tempo real, os scripts lançam um servidor por seed (porta `PORTA_BASE + seed`) e jogam as 20 seeds em paralelo.

### 4.4 Pré-processamento e data leakage
- **Pré-processamento:** não há. O agente usa o estado do jogo tal como vem do servidor.
- **Data leakage:** os parâmetros foram escolhidos apenas com as seeds de treino (`otimizar.py`). As seeds de teste só foram usadas na avaliação final (`avaliar.py`) e na análise de comportamento (`comportamento.py`), e o agente não foi alterado depois disso. A seed 42, usada nos testes rápidos durante o desenvolvimento, não pertence a nenhum dos dois conjuntos.

### 4.5 Reprodutibilidade
- **Mesma seed, mesmo jogo:** o dummy com a seed 42, corrido 3 vezes (com e sem reiniciar o servidor), deu sempre score 110, 1 onda, 3 vidas perdidas e 853 estados (`testar_seed.py`).
- **Entre ambientes:** o mesmo teste deu resultados idênticos em Ubuntu/WSL com Python 3.14.4 e em Windows com Python 3.12.
- **Jogos em paralelo:** antes de otimizar, o `otimizar.py` joga os parâmetros iniciais duas vezes nas 20 seeds e confirma que os resultados são iguais.
- **Clone limpo:** clonámos o repositório numa pasta nova de outro computador (Windows, Python 3.12), montámos o ambiente seguindo as [Run Instructions](#run-instructions) e corremos o `avaliar.py`. Os 80 resultados por jogo (`resultados/avaliacao_teste.csv`) foram idênticos aos originais.
- **Ambiente:** dependências em `pyproject.toml`; versões exatas em `requirements-lock.txt` (`ai-game-framework==1.3.1`, `numpy==2.5.5`, `websockets==17.4`); `matplotlib` só para os gráficos.

---

## 5. Evaluation and conclusion

### 5.1 Resultados
Resultados nas 20 seeds de teste (100–119), 30 fps, limite de 3000 estados por jogo (`avaliar.py`; dados por jogo em `resultados/avaliacao_teste.csv`):

| Agente | Score (média ± dp) | Score min / max | Waves (média ± dp) | Lives lost (média ± dp) | Passos (média ± dp) |
|---|---|---|---|---|---|
| dummy (trivial) | 207,0 ± 103,3 | 0 / 340 | 1,45 ± 0,60 | 3,00 ± 0,00 | 844 ± 239 |
| scripted (simples) | 367,5 ± 149,5 | 0 / 780 | 2,10 ± 0,72 | 3,00 ± 0,00 | 675 ± 170 |
| heurístico (inicial) | 536,5 ± 185,2 | 200 / 810 | 2,95 ± 1,00 | 3,00 ± 0,00 | 975 ± 276 |
| **heurístico (otimizado)** | **2327,5 ± 88,3** | **2120 / 2560** | **10,00 ± 0,32** | **0,10 ± 0,31** | **3000 ± 0** |

### 5.2 Comportamento dos agentes

![Figura 2 — Comportamento dos agentes](figuras/fig2_comportamento.png)

*Figura 2 — Comportamento dos 4 agentes nas 20 seeds de teste (`comportamento.py`). Esquerda: fração do tempo de jogo que a nave passa em cada posição horizontal. Direita: vidas perdidas ao longo do tempo de jogo (média nas 20 seeds; 3000 estados = 100 s a 30 fps).*

O dummy espalha-se por todo o ecrã, incluindo as extremidades. O scripted e o heurístico inicial concentram-se nas colunas dos aliens que perseguem. O agente otimizado passa a maior parte do tempo no centro (x = 4–6) e quase nunca nas extremidades, onde só teria uma direção de fuga. Este comportamento não está programado explicitamente: resulta dos parâmetros otimizados. Na perda de vidas, o scripted é o que morre mais cedo (primeira vida aos ~4 s); a fuga do heurístico inicial atrasa a primeira morte para ~9 s, mas não evita as 3 mortes até ~47 s; o agente otimizado perde apenas 2 vidas em 20 jogos de 100 s.

### 5.3 Comparação com as baselines

![Figura 3 — Comparação com as baselines](figuras/fig3_comparacao.png)

*Figura 3 — Distribuição do game score, das ondas limpas e das vidas perdidas nas 20 seeds de teste, para cada agente (boxplot: a linha laranja é a mediana, o triângulo verde a média, a caixa o intervalo interquartil e os círculos os outliers).*

O agente otimizado é claramente superior: o seu pior jogo (2120 pontos) é melhor do que o melhor jogo de qualquer outro agente (810), e as caixas não se sobrepõem. É também o mais consistente (desvio padrão de 88, contra 103–185 dos restantes). Nas vidas perdidas, os três primeiros agentes perdem sempre as 3 vidas antes do limite, enquanto o otimizado não perde nenhuma em 18 dos 20 jogos.

### 5.4 Curva de aprendizagem

![Figura 4 — Curva de aprendizagem](figuras/fig4_learning_curve.png)

*Figura 4 — Evolução da fitness (score médio nas 20 seeds de treino) ao longo das 8 gerações do algoritmo evolutivo: melhor indivíduo, média da população e intervalo entre o pior e o melhor. A linha cinzenta é a fitness dos parâmetros iniciais e a linha verde o score médio do agente otimizado nas seeds de teste.*

O melhor indivíduo estabiliza a partir da geração 3 (2365), quatro vezes acima dos parâmetros iniciais (574). A média da população sobe muito na geração 1, quando os indivíduos passam a ser mutações dos melhores, mas volta a descer depois da geração 3: alguns filhos caem para perto de 500 pontos, o que mostra que o desempenho é muito sensível a pequenas alterações nos parâmetros. O score nas seeds de teste (2327,5) é quase igual ao de treino, por isso os parâmetros generalizam para jogos nunca vistos.

### 5.5 O que funciona e porquê
- **A fuga a aliens em mergulho é a ideia que mais pesa.** Só os aliens em mergulho tiram vidas; o scripted, que os ignora, é o que morre mais cedo. Acrescentar a fuga aumenta o tempo de sobrevivência em 44% e o score em 46%.
- **Os parâmetros importam mais do que as regras.** Com as mesmas regras, os parâmetros otimizados multiplicam o score por 4,3 e reduzem as vidas perdidas de 3,00 para 0,10. Fugir tarde, atacar os aliens mais baixos e disparar com mais tolerância deixa mais tempo para atacar sem aumentar o risco, e mantém a nave no centro (Figura 2).
- **Os resultados generalizam:** treino 2365, teste 2327,5.
- **A diferença é robusta ao spread:** as distribuições não se sobrepõem (Figura 3).

### 5.6 Onde e porquê falha
O agente otimizado perdeu apenas 2 vidas nas 20 seeds de teste (`resultados/eventos_vidas.csv`):

| Seed | Momento | Nave em x | Alien em mergulho mais próximo | Distância horizontal |
|---|---|---|---|---|
| 107 | estado 1386 (~46 s) | 7,0 | x = 5,42; y = 0,54 | 1,58 |
| 119 | estado 2573 (~86 s) | 5,0 | x = 6,65; y = 0,53 | 1,65 |

Os dois casos têm o mesmo padrão: no estado anterior à colisão, o alien já estava quase no chão (y ≈ 0,5), mas a ~1,6 casas na horizontal, acima do `dist_perigo` otimizado (1,35). Para o agente o alien não era perigoso, e não fugiu; no estado seguinte, o alien atingiu a nave. As duas falhas acontecem tarde no jogo, quando os mergulhos já são mais rápidos. A causa é estrutural: o agente usa limiares de distância fixos e não prevê a trajetória dos aliens. A otimização escolheu um `dist_perigo` pequeno porque fugir menos deixa mais tempo para atacar — um compromisso que compensa quase sempre, mas falha nos mergulhos mais rápidos.

### 5.7 Impacto das nossas escolhas
| Escolha | Comparação | Score médio (teste) | Sobrevivência |
|---|---|---|---|
| Perseguir os aliens | dummy → scripted | 207,0 → 367,5 (+78%) | 844 → 675 estados (−20%) |
| Acrescentar a fuga | scripted → heurístico inicial | 367,5 → 536,5 (+46%) | 675 → 975 estados (+44%) |
| Otimizar os parâmetros | heurístico inicial → otimizado | 536,5 → 2327,5 (×4,3) | 975 → 3000 estados (limite) |

Escolhas metodológicas com impacto:
- **Limite de 3000 estados:** sem ele, *lives lost* seria sempre 3 e não distinguiria os agentes.
- **30 fps fixos:** a 300 fps os resultados mudam, por isso acelerámos com servidores em paralelo em vez de aumentar a taxa de frames.
- **Seeds de treino e de teste separadas:** permitem afirmar que o resultado de teste não está inflacionado pela otimização.

### 5.8 Limitações
- **Teto do limite de estados.** O agente otimizado chega sempre aos 3000 estados sem perder o jogo, por isso não sabemos quanto tempo sobreviveria sem limite, e o seu score mede sobretudo a velocidade a que limpa ondas.
- **Orçamento de otimização pequeno.** Só 8 indivíduos × 8 gerações. O melhor indivíduo da geração 0 já era aleatório (2279) e as mutações só o melhoraram até 2365, o que sugere que podemos ter ficado num ótimo local.
- **O agente não prevê trajetórias**, e falha com mergulhos rápidos no fim da descida (secção 5.6).
- **Experiências lentas.** O jogo corre em tempo real e não pode ser acelerado; cada avaliação de 20 seeds demora até 100 s, mesmo em paralelo.
- **20 seeds de teste** chegam para separar claramente os agentes, mas um intervalo de confiança mais apertado exigiria mais seeds.

### 5.9 Próximos passos
- Avaliar com um limite de estados maior, para medir a sobrevivência real do agente otimizado.
- Estimar a velocidade dos aliens a partir de dois estados seguidos e fugir com base na posição prevista, ou fazer o `dist_perigo` crescer com a onda.
- Aumentar o orçamento de otimização (população e gerações maiores, mutação decrescente) e usar uma fitness que penalize também as vidas perdidas.
- Comparar com uma abordagem de reinforcement learning sobre o estado compacto, usando este agente como baseline.

### 5.10 Conclusão
Um agente simples, com 4 parâmetros interpretáveis afinados por um algoritmo evolutivo, obtém 11 vezes o score do agente aleatório e 6 vezes o do agente scripted nas seeds de teste, quase sem perder vidas. A maior parte do ganho vem da otimização dos parâmetros, que descobriu uma estratégia (fugir tarde, atacar os aliens mais baixos, ficar no centro) que não tínhamos previsto. A principal fraqueza — não prever trajetórias — é também o próximo passo mais claro.

---

## 6. Issues
Não encontrámos bugs confirmados no template. Registamos duas observações:

### 6.1 Os resultados dependem do `--fps`
- **Descrição:** com a mesma seed e o mesmo agente, o resultado muda com a taxa de frames do servidor. Pelo menos parte da diferença vem de o limite de estados ser contado em frames, mas também muda a frequência com que o agente decide em cada segundo de jogo. Não sabemos se é intencional; tem impacto em quem tentar acelerar experiências.
- **Passos para reproduzir:**
  1. `python3 -m server.server --seed 42` → `python3 testar_seed.py --agente dummy --seed 42` → score 110, 3 vidas perdidas, 853 estados;
  2. `python3 -m server.server --seed 42 --fps 300` → mesmo comando → score 80, 0 vidas perdidas, 3000 estados.

### 6.2 Aliens em posições não inteiras
- **Descrição:** na onda 1 há aliens em x = 3,5 e x = 6,5, enquanto a nave só ocupa posições inteiras. Verificámos que não é um problema: o agente scripted, que dispara com tolerância de 0,5, limpa a onda 1, por isso estes aliens podem ser atingidos.

---

## Run Instructions

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements-lock.txt
pip install -e .
pip install matplotlib            # só para os gráficos
```

**Jogar com o agente final** (dois terminais; no browser, `http://localhost:8765/`):
```bash
python3 -m server.server --seed 42              # terminal 1
python3 -m agents.heuristic_agent --otimizado   # terminal 2
```

**Reproduzir os resultados** (cada script lança os seus próprios servidores):
```bash
python3 otimizar.py        # otimização nas seeds de treino (~1h30)
python3 avaliar.py         # avaliação nas seeds de teste (~7 min)
python3 comportamento.py   # Figura 2 e vidas perdidas (~7 min)
python3 graficos.py        # Figuras 3 e 4
```

Os scripts usam um servidor por seed na porta `PORTA_BASE + seed`, definida no início de cada script. Se alguma porta estiver ocupada por outro programa (num dos nossos PCs Windows, a 8900 estava a ser usada), basta mudar `PORTA_BASE`.

**Estrutura do repositório:**
| Caminho | Conteúdo |
|---|---|
| `agents/` | `dummy_agent.py` e `manual_agent.py` (template), `scripted_agent.py`, `heuristic_agent.py` |
| `server/`, `tests/` | jogo e testes do template |
| `config.py` | seeds de treino e teste, limite de estados, fps |
| `testar_seed.py` | joga um jogo com um agente e uma seed |
| `otimizar.py` | algoritmo evolutivo nas seeds de treino |
| `avaliar.py` | avaliação dos 4 agentes nas seeds de teste |
| `comportamento.py` | Figura 2 e registo das vidas perdidas |
| `graficos.py` | Figuras 3 e 4 |
| `resultados/` | CSV e JSON gerados pelos scripts |
| `figuras/` | figuras do relatório |