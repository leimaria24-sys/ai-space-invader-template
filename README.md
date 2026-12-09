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
|113498|Sebastião Filipe|sebastiaofiliepe04@ua.pt |
| | | |
| | | |

- Group number:
- Course and academic year:

## Agent Architecture
Fill in: describe the agent your group built. Keep each answer short and concrete.

### 1. Overview
- Type of agent (reactive, model-based, goal-based, utility-based, learning, hybrid) and why:

### 2. Perception
- Which fields of the state does the agent use (`player_x`, `aliens`, `lasers`, `valid_actions`, ...)?
- Derived features (distances, danger zones, predicted alien positions, ...):

### 3. Decision Making
- Algorithm (rules, search, heuristics, evolved controller, ...):
- Priorities when goals conflict (dodge, shoot, reposition):

### 4. Actions
- How the agent chooses between `move WEST`, `move EAST`, `shoot` and doing nothing:

### 5. Parameters and Training (if any)
- Tuned or learned parameters, method, seed used (`--seed`):

### 6. Results
| Seed | Waves cleared | Final score | Lives lost |
|---|---|---|---|
| | | | |

### 7. Limitations and Future Work
-

### 8. Run Instructions
```bash
python3 -m agents.<your_agent>
```


---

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
[Figura 2 — comportamento do jogo]
[Figura 3 — comparação com as baselines, com spread]
[Figura 4 — learning curve / diagnóstico]

[o que funciona e porquê; onde falha e porquê; impacto das escolhas; limitações; próximos passos]

### Issues
[bugs, exploits ou regras injustas encontradas no template: descrição, passos para reproduzir, seed]

Open question: os aliens começam em x = 3.5 e x = 6.5, mas a nave só ocupa posições inteiras. Verificar se esses aliens podem ser atingidos.

