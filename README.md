# <img src="assets/logo.svg" alt="logo" width="128" height="128" align="middle"> Space Invaders

A Space Invaders game implementation using the `ai-game-framework` (version 1.3.0 or newer).
Template for the student groups: fork this repository and develop your agent on top of it.
Documentation: <https://detiuaveiro.github.io/ai-space-invader-template/>

## Features
- Real-time backend server.
- Web-based viewer with Canvas API.
- Dummy agent (random walker/shooter).
- Manual agent (terminal-based A/D/Space control).
- Reproducible runs with `--seed`.

## Game Rules and Difficulty
- The player moves one cell West or East per action and shoots a laser (0.5 s cooldown).
- A diving alien that touches the player costs a life and resets the score to the last checkpoint.
- A diving alien that reaches the bottom costs 10 points (never below the checkpoint).
- Clearing a wave gives 100 points, sets a checkpoint and starts a harder wave.
- Difficulty grows with the wave and the score:
  - dive speed: 8 up to 14 (+0.5 per wave, +0.01 per point);
  - time between dives: 3 s down to 1 s (-0.2 s per wave, -0.005 s per point);
  - simultaneous divers: 1, plus one every two waves, up to 3;
  - from wave 3 the squad has three rows (15 aliens).

## Setup & Running the Game

### 1. Prerequisites
- Python 3.10+ installed on your host.

### 2. Create and Activate Virtual Environment
Create a virtual environment (`venv`) to isolate dependencies:
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
Install the project and its dependencies (declared in `pyproject.toml`: `ai-game-framework`, `numpy`, `websockets`):
```bash
pip install -e .
```

### 4. Run the Game Server
Start the backend server (which also serves the frontend web viewer):
```bash
python3 -m server.server
```
Options (`python3 -m server.server --help`):

| Option | Default | Meaning |
|---|---|---|
| `--host`, `-H` | `0.0.0.0` | Address to bind |
| `--port`, `-p` | `8765` | Port of the viewer and of the WebSocket (`/ws`) |
| `--seed`, `-s` | none | Seed of the numpy random generator; without it the seed comes from system entropy |
| `--fps`, `-f` | `30` | Simulation frames per second |

With a seed, every reset replays the same alien dive sequence.

### 5. Open the Viewer
Open your web browser and navigate to:
```
http://localhost:8765/
```

### 6. Run the Agents
In a separate terminal (ensure the virtual environment is activated):

- **Dummy Agent**:
  ```bash
  python3 -m agents.dummy_agent [--seed N] [--uri ws://localhost:8765/ws]
  ```

- **Manual Agent (Terminal A/D/Space control)**:
  ```bash
  python3 -m agents.manual_agent
  ```

## Development
The project structure:
- `server/`: Game logic, server implementation, and visualizer assets (inside `server/viewer/`).
- `agents/`: Autonomous and manual agent implementations.
- `tests/`: Game unit tests.

## Group Identification
Fill in before submitting.

| Number | Name | E-mail |
|---|---|---|
|114098|Maria Lei|marialei@ua.pt|
|113498|Sebastião Filipe|sebastiaofilipe04@ua.pt |

- Group number:
- Course and academic year:

## Agent Architecture
### 1. Overview
- Type of agent (reactive, model-based, goal-based, utility-based, learning, hybrid) and why: **híbrido — reativo com parâmetros aprendidos.** Em cada frame decide apenas a partir do estado atual, com regras por prioridades (reativo); os parâmetros dessas regras são afinados automaticamente por otimização evolutiva nas seeds de treino (aprendizagem). Escolhemos esta abordagem porque é rápida o suficiente para decidir em cada frame (~33 ms), é interpretável (conseguimos explicar cada ação) e é viável no tempo do projeto, ao contrário de RL ou imitation learning.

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

### 2. Perception
- Which fields of the state does the agent use: `player_x`, `aliens` (`x`, `y`, `is_diving`, `active`) e `valid_actions`.
- Derived features:
  - **alvo** — o alien vivo que minimiza `|x_alien − player_x| + peso_altura · y_alien` (com `peso_altura = 0` é o mais próximo na horizontal; valores maiores preferem aliens mais baixos);
  - **aliens perigosos** — aliens vivos a mergulhar (`is_diving`) que já estão abaixo de `altura_perigo` e a menos de `dist_perigo` casas na horizontal.

### 3. Decision Making
- Algorithm: regras por prioridades com 4 parâmetros afinados por otimização evolutiva.
- Priorities when goals conflict: **1) fugir** de aliens perigosos (só os aliens a mergulhar tiram vidas); **2) disparar** se o alvo estiver alinhado; **3) reposicionar** em direção ao alvo. Fugir vem primeiro porque o agente scripted, que não foge, fazia pontos mas perdia as 3 vidas em ~13 s.

### 4. Actions
- How the agent chooses: se houver perigo, testa `move WEST` e `move EAST` (só se estiverem em `valid_actions`) e escolhe a que deixa a nave mais longe do alien perigoso mais próximo. Sem perigo: `shoot` se `|dx| ≤ margem_tiro` e o disparo estiver disponível (fora do cooldown); senão `move` na direção do alvo; se nenhuma ação fizer sentido, não faz nada.

### 5. Parameters and Training (if any)

| Parâmetro | Significado | Search space | Valor inicial |
|---|---|---|---|
| `dist_perigo` | distância horizontal a partir da qual um alien a mergulhar é perigoso | [0.5, 4.0] | 1.5 |
| `altura_perigo` | altura abaixo da qual um alien a mergulhar é perigoso | [1, 8] | 4.0 |
| `peso_altura` | peso da altura na escolha do alvo | [0.0, 2.0] | 0.0 |
| `margem_tiro` | diferença máxima em x para disparar | {0.5, 0.75, 1.0} | 0.5 |

- Method: otimização evolutiva [detalhes depois do #9]; fitness = score médio nas seeds de treino 0–19; seeds de teste 100–119 nunca usadas na afinação.

### 6. Results
Resumo nas 20 seeds de teste (100–119); resultados por seed em `resultados/avaliacao_teste.csv` e tabela completa na secção *Evaluation and Conclusion*.

| Agente | Waves cleared | Final score | Lives lost |
|---|---|---|---|
| dummy | 1.45 ± 0.60 | 207.0 ± 103.3 | 3.00 ± 0.00 |
| scripted | 2.10 ± 0.72 | 367.5 ± 149.5 | 3.00 ± 0.00 |
| heurístico (inicial) | 2.95 ± 1.00 | 536.5 ± 185.2 | 3.00 ± 0.00 |
| **heurístico (otimizado)** | **10.00 ± 0.32** | **2327.5 ± 88.3** | **0.10 ± 0.31** |

### 7. Limitations and Future Work
- Limiares de distância fixos, sem previsão de trajetória: falha com mergulhos rápidos no fim do jogo.
- Orçamento de otimização pequeno (8 × 8) e possível ótimo local.
- O limite de 3000 estados esconde a sobrevivência real do agente otimizado.
- Detalhes nas secções *Limitações* e *Próximos passos*.

### 8. Run Instructions
```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements-lock.txt
pip install -e .
pip install matplotlib            # só para os gráficos

# jogar com o agente final (num terminal: python3 -m server.server --seed 42)
python3 -m agents.heuristic_agent --otimizado

# reproduzir os resultados (cada script lança os seus próprios servidores)
python3 otimizar.py               # otimização nas seeds de treino (~1h30)
python3 avaliar.py                # avaliação nas seeds de teste (~7 min)
python3 comportamento.py          # figura 2 e vidas perdidas (~7 min)
python3 graficos.py               # figuras 3 e 4
```
Os scripts usam um servidor por seed na porta `PORTA_BASE + seed`. Se alguma porta estiver ocupada (num dos nossos PCs Windows, a 8900 estava a ser usada por outro programa), basta mudar `PORTA_BASE` no início do script.

## FAA — Project 2

- **Topic:** Space Invaders (topic 2)
- **Project in one line:** agente heurístico para Space Invaders com parâmetros otimizados automaticamente, comparado com um agente aleatório e um agente scripted.

### Problem
- **Game:** grelha 11 × 11; a nave está na linha de baixo (y = 0) e move-se uma casa para West ou East, ou dispara (cooldown de 0,5 s). Os aliens mergulham na direção da nave; um alien a mergulhar que toque na nave custa uma vida e repõe o score no último checkpoint. Limpar uma onda dá 100 pontos, cria um checkpoint e começa uma onda mais difícil.
- **Observations:** a cada frame (30 fps) o agente recebe um estado com `player_x`, `lives`, `wave`, `score`, `game_over`, `aliens` (posição `x`, `y`, `is_diving`, `active`), `lasers` e `valid_actions`.
- **Actions:** `move WEST`, `move EAST`, `shoot` ou nada (`None`).
- **Goal:** maximizar o score e as ondas limpas, minimizando as vidas perdidas.
- **Why this topic:** o problema, as observações e as métricas estão bem definidos e o jogo é reprodutível com uma seed, o que nos permite concentrar o trabalho na conceção do agente e numa avaliação rigorosa.
### Methodology
- **Metrics:**
  - **Game score** — é o objetivo do próprio jogo; junta aliens abatidos, o bónus de 100 pontos por onda e as penalizações (alien que chega ao fundo, regresso ao checkpoint ao perder uma vida).
  - **Waves cleared** (`wave − 1`) — mede até onde o agente progride; como a dificuldade aumenta em cada onda, mais ondas significa sobreviver a condições mais difíceis.
  - **Lives lost** (`3 − lives`) — mede a segurança do agente; o score sozinho esconde comportamentos arriscados, porque volta ao checkpoint quando se perde uma vida.
  - **Steps survived** (métrica auxiliar) — número de estados até ao fim do jogo; mede quanto tempo o agente aguenta.
- **Episode limit:** cada jogo termina no `game_over` ou ao fim de [3000] estados. Sem este limite, *lives lost* seria sempre 3, porque o jogo só acaba quando se perdem as 3 vidas.
- **Baselines:** dummy agent do template (trivial, ações aleatórias) e [nome do agente scripted] (simples, regras escritas à mão).
- **Seeds:** afinação nas seeds [0–19]; avaliação nas seeds [100–119], nunca usadas na afinação. Em cada jogo, o servidor e o agente usam a mesma seed.
- **Spread:** média ± desvio padrão, mínimo e máximo em [20] seeds.
- **Reproducibility check:** o dummy agent com a seed 42 foi corrido 3 vezes (servidor reiniciado e não reiniciado) e deu resultados idênticos (score 110, 1 onda limpa, 3 vidas perdidas, 853 estados recebidos). O servidor repete a mesma sequência de jogo para a mesma seed em cada jogo novo. Script: `testar_seed.py`.
- **Environment:** Python 3.14.4 (Ubuntu em WSL); dependências em `pyproject.toml`; versões exatas em `requirements-lock.txt` (`ai-game-framework==1.3.1`, `numpy==2.5.5`, `websockets==17.4`).
- **Data leakage:** não há pré-processamento ajustado aos dados. Os parâmetros do agente foram escolhidos apenas com as seeds de treino (0–19, `otimizar.py`); as seeds de teste (100–119) só foram usadas uma vez, na avaliação final (`avaliar.py`), e o agente não foi alterado depois disso. A seed 42, usada nos testes rápidos durante o desenvolvimento, não pertence a nenhum dos dois conjuntos.

To reproduce:

    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements-lock.txt
    pip install -e .
    python3 -m server.server --seed 42          # terminal 1
    python3 testar_seed.py --seed 42            # terminal 2

### Evaluation and Conclusion
[tabela de resultados: média ± dp, min/max, para o dummy, o scripted e o nosso agente]

[Figura 1 — diagrama da arquitetura do agente]
![Figura 2 — Comportamento dos agentes](figuras/fig2_comportamento.png)

*Figura 2 — Comportamento dos 4 agentes nas 20 seeds de teste (`comportamento.py`). Esquerda: fração do tempo de jogo que a nave passa em cada posição horizontal. Direita: vidas perdidas ao longo do tempo de jogo (média nas 20 seeds; 3000 estados = 100 s a 30 fps).*

O dummy espalha-se por todo o ecrã, incluindo as extremidades. O scripted e o heurístico inicial concentram-se nas colunas dos aliens que perseguem. O agente otimizado passa a maior parte do tempo no centro (x = 4–6) e quase nunca nas extremidades, onde só teria uma direção de fuga. Este comportamento não está programado explicitamente: resulta dos parâmetros otimizados. Na perda de vidas, o scripted é o que morre mais cedo (primeira vida aos ~4 s), a fuga do heurístico inicial atrasa a primeira morte para ~9 s mas não evita as 3 mortes até ~47 s, e o agente otimizado perde apenas 2 vidas em 20 jogos de 100 s.

![Figura 3 — Comparação com as baselines](figuras/fig3_comparacao.png)

*Figura 3 — Distribuição do game score, das ondas limpas e das vidas perdidas nas 20 seeds de teste (100–119), para cada agente (boxplot: a linha laranja é a mediana, o triângulo verde a média, a caixa o intervalo interquartil e os círculos os outliers). Limite de 3000 estados por jogo, 30 fps.*

O agente heurístico otimizado é claramente superior: o seu pior jogo (2120 pontos) é melhor do que o melhor jogo de qualquer outro agente (810), e as caixas não se sobrepõem. É também o mais consistente (desvio padrão de 88, contra 103–185 dos restantes). Cada escolha de design melhora o resultado: ir atrás dos aliens (scripted) aumenta o score face ao dummy mas reduz o tempo de sobrevivência; acrescentar a fuga (heurístico inicial) aumenta o score e a sobrevivência; e otimizar os parâmetros multiplica o score por 4,3. Nas vidas perdidas, os três primeiros agentes perdem sempre as 3 vidas antes do limite, enquanto o otimizado não perde nenhuma em 18 dos 20 jogos.

![Figura 4 — Curva de aprendizagem](figuras/fig4_learning_curve.png)

*Figura 4 — Evolução da fitness (score médio nas 20 seeds de treino) ao longo das 8 gerações do algoritmo evolutivo: melhor indivíduo, média da população e intervalo entre o pior e o melhor. A linha cinzenta é a fitness dos parâmetros iniciais e a linha verde o score médio do agente otimizado nas seeds de teste.*

O melhor indivíduo estabiliza a partir da geração 3 (2365), quatro vezes acima dos parâmetros iniciais (574). A média da população sobe muito na geração 1, quando os indivíduos passam a ser mutações dos melhores, mas volta a descer depois da geração 3: alguns filhos, com mutações de 15% do intervalo, caem para perto de 500 pontos. Isto mostra que o desempenho é muito sensível a pequenas alterações nos parâmetros. O score nas seeds de teste (2327,5) é quase igual ao de treino, o que indica que os parâmetros generalizam para jogos nunca vistos.

### O que funciona e porquê
- **A fuga a aliens em mergulho é a ideia que mais pesa.** Só os aliens em mergulho tiram vidas; o scripted, que os ignora, faz pontos mas é o que morre mais cedo (675 ± 170 estados, contra 844 ± 239 do dummy). Acrescentar a fuga (heurístico inicial) aumenta o tempo de sobrevivência em 44% (975 ± 276) e o score em 46%.
- **Os parâmetros importam mais do que as regras.** Com as mesmas regras, os parâmetros otimizados multiplicam o score por 4,3 (536,5 → 2327,5) e reduzem as vidas perdidas de 3,00 para 0,10. A otimização encontrou uma estratégia que não tínhamos previsto: fugir só no último momento (`altura_perigo = 1,43`, `dist_perigo = 1,35`), atacar primeiro os aliens mais baixos (`peso_altura = 1,07`), que são os próximos a mergulhar, e disparar com mais tolerância (`margem_tiro = 1,0`). Como consequência, a nave fica no centro do ecrã, onde tem saída para os dois lados (Figura 2).
- **Os resultados generalizam.** O score do agente otimizado nas seeds de teste (2327,5) é quase igual ao das seeds de treino (2365), por isso os parâmetros não ficaram "decorados" para os jogos de treino.
- **A diferença é robusta ao spread.** O pior jogo do agente otimizado (2120) é melhor do que o melhor jogo de qualquer outro agente (810), e é também o agente com menor desvio padrão (88).


### Onde e porquê falha
O agente otimizado perdeu apenas 2 vidas nas 20 seeds de teste (`resultados/eventos_vidas.csv`): seed 107 aos ~46 s e seed 119 aos ~86 s. Os dois casos têm o mesmo padrão: no estado anterior à colisão, o alien a mergulhar já estava quase no chão (y ≈ 0,5), mas a ~1,6 casas na horizontal, acima do `dist_perigo` otimizado (1,35). Para o agente o alien não era perigoso, e não fugiu; no frame seguinte, o alien atingiu a nave. As duas falhas acontecem tarde no jogo, quando a velocidade dos mergulhos já aumentou. A causa é estrutural: o agente usa limiares de distância fixos e não prevê a trajetória dos aliens. A otimização escolheu um `dist_perigo` pequeno porque fugir menos deixa mais tempo para atacar, um compromisso que compensa quase sempre mas falha nos mergulhos mais rápidos.

### Impacto das nossas escolhas
| Escolha | Comparação | Efeito no score médio (teste) | Efeito na sobrevivência |
|---|---|---|---|
| Perseguir os aliens | dummy → scripted | 207,0 → 367,5 (+78%) | 844 → 675 estados (−20%) |
| Acrescentar a fuga | scripted → heurístico inicial | 367,5 → 536,5 (+46%) | 675 → 975 estados (+44%) |
| Otimizar os parâmetros | heurístico inicial → otimizado | 536,5 → 2327,5 (×4,3) | 975 → 3000 estados (limite) |

Outras escolhas metodológicas com impacto:
- **Limite de 3000 estados por jogo.** Sem ele, *lives lost* seria sempre 3, porque o jogo só acaba quando se perdem as 3 vidas. Com ele, esta métrica passa a distinguir o agente otimizado (0,10) dos restantes (3,00).
- **30 fps fixos.** Testámos `--fps 300` para acelerar a otimização, mas os resultados mudaram (dummy, seed 42: 110 pontos e 3 vidas perdidas a 30 fps; 80 pontos e 0 vidas perdidas a 300 fps). Por isso mantivemos 30 fps e acelerámos correndo as seeds em paralelo, com um servidor por seed.
- **Seeds de treino e de teste separadas** (0–19 e 100–119), o que permite afirmar que o resultado de teste não está inflacionado pela otimização.


### Limitações
- **Teto do limite de estados.** O agente otimizado chega sempre aos 3000 estados (100 s) sem perder o jogo, por isso não sabemos quanto tempo sobreviveria sem limite, e o seu score mede sobretudo a velocidade a que limpa ondas.
- **Orçamento de otimização pequeno.** Só 8 indivíduos × 8 gerações (menos de 64 avaliações distintas). O melhor indivíduo da geração 0 já era aleatório (2279) e as mutações só o melhoraram até 2365, o que sugere que podemos ter ficado num ótimo local. O desempenho é também muito sensível aos parâmetros: a média da população desce para ~1500 depois da geração 3 (Figura 4).
- **O agente não prevê trajetórias.** Usa limiares de distância fixos, e falha quando um alien em mergulho rápido se desloca na horizontal no fim da descida (as 2 vidas perdidas no teste).
- **Experiências lentas.** O jogo corre em tempo real e os resultados dependem do `--fps`, por isso não é possível acelerar a simulação; cada avaliação de 20 seeds demora até 100 s, mesmo em paralelo.
- **Avaliação em 20 seeds.** Chega para separar claramente os agentes, mas um intervalo de confiança mais apertado exigiria mais seeds.

### Próximos passos
- Avaliar com um limite de estados maior (ou sem limite), para medir a sobrevivência real do agente otimizado.
- Estimar a velocidade dos aliens a partir de dois estados seguidos e fugir com base na posição prevista, ou fazer o `dist_perigo` crescer com a onda.
- Aumentar o orçamento de otimização (população e gerações maiores, mutação decrescente ao longo das gerações) e usar uma fitness que penalize também as vidas perdidas.
- Comparar com uma abordagem de reinforcement learning sobre o estado compacto, usando este agente como baseline.

### Issues
[bugs, exploits ou regras injustas encontradas no template: descrição, passos para reproduzir, seed]

Open question: os aliens começam em x = 3.5 e x = 6.5, mas a nave só ocupa posições inteiras. Verificar se esses aliens podem ser atingidos.

