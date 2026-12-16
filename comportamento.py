import asyncio
import csv
import json
import logging
import subprocess
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg") #grava as figuras sem abrir janelas
import matplotlib.pyplot as plt
import websockets
from agents.dummy_agent import DummyAgent
from agents.scripted_agent import ScriptedAgent
from agents.heuristic_agent import HeuristicAgent, PARAMS_DEFAULT
from config import SEEDS_TESTE, MAX_PASSOS, FPS

logging.getLogger().setLevel(logging.WARNING) #esconde a mensagem de cada acao

PORTA_BASE = 20000 #o servidor da seed s fica na porta 20000 + s
HOST = "127.0.0.1" #no windows localhost as vezes tenta ipv6 primeiro

with open("resultados/melhores_params.json") as f:
    PARAMS_OTIM = json.load(f)["params"]

AGENTES = [
    ("dummy", DummyAgent, None),
    ("scripted", ScriptedAgent, None),
    ("heuristico_inicial", HeuristicAgent, PARAMS_DEFAULT),
    ("heuristico_otimizado", HeuristicAgent, PARAMS_OTIM),
]
NOMES = {
    "dummy": "Dummy (trivial)",
    "scripted": "Scripted (simples)",
    "heuristico_inicial": "Heurístico (inicial)",
    "heuristico_otimizado": "Heurístico (otimizado)",
}

def ligar_servidores():
    procs = []
    for s in SEEDS_TESTE:
        cmd = [sys.executable, "-m", "server.server", "--seed", str(s), "--port", str(PORTA_BASE + s), "--fps", str(FPS)]
        procs.append(subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    return procs

async def esperar_servidores():
    for s in SEEDS_TESTE:
        for _ in range(120): #ate 60 segundos por servidor
            try:
                _, w = await asyncio.open_connection(HOST, PORTA_BASE + s)
                w.close()
                break
            except OSError:
                await asyncio.sleep(0.5)
        else:
            raise RuntimeError(f"o servidor da seed {s} nao arrancou")
    await asyncio.sleep(2) #margem extra depois de todos responderem
    print("servidores prontos")

def evento(s, passo):
    px = s["player_x"]
    mergulho = [a for a in s["aliens"] if a["active"] and a["is_diving"]]
    if not mergulho:
        return {"passo": passo, "player_x": px, "alien_x": "", "alien_y": "", "n_mergulho": 0}
    a = min(mergulho, key=lambda a: ((a["x"] - px) ** 2 + a["y"] ** 2) ** 0.5) #alien a mergulhar mais perto da nave
    return {"passo": passo, "player_x": px, "alien_x": a["x"], "alien_y": a["y"], "n_mergulho": len(mergulho)}

async def jogar(classe, params, seed):
    uri = f"ws://{HOST}:{PORTA_BASE + seed}/ws"
    if params is None:
        agente = classe(server_uri=uri, seed=seed)
    else:
        agente = classe(server_uri=uri, seed=seed, params=params)
    posicoes = [] #player_x em cada passo
    vidas = [] #vidas perdidas ate cada passo
    eventos = [] #momentos em que se perdeu uma vida
    anterior = None #estado do passo anterior
    passos = 0
    async with websockets.connect(uri) as ws:
        await ws.send(json.dumps({"client": "agent"}))
        async for msg in ws:
            data = json.loads(msg)
            if data.get("type") not in ("state", "update"):
                continue
            passos += 1
            if anterior and data["lives"] < anterior["lives"]:
                eventos.append(evento(anterior, passos))
            posicoes.append(data["player_x"])
            vidas.append(3 - data["lives"])
            anterior = data
            if data.get("game_over") or passos >= MAX_PASSOS:
                return posicoes, vidas, eventos
            agente.current_state = data
            acao = await agente.deliberate()
            if acao:
                await ws.send(json.dumps(acao))

async def main():
    procs = ligar_servidores()
    pos = {}
    curvas = {}
    linhas = []
    try:
        await esperar_servidores()
        for nome, classe, params in AGENTES:
            res = await asyncio.gather(*[jogar(classe, params, s) for s in SEEDS_TESTE])
            pos[nome] = [x for p, _, _ in res for x in p]
            curvas[nome] = np.mean([v + [v[-1]] * (MAX_PASSOS - len(v)) for _, v, _ in res], axis=0) #depois do fim do jogo as vidas perdidas ficam iguais
            for s, (_, _, ev) in zip(SEEDS_TESTE, res):
                for e in ev:
                    linhas.append({"agente": nome, "seed": s, **e})
            print(f"{nome} terminado")
    finally:
        for p in procs:
            p.terminate()

    with open("resultados/eventos_vidas.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["agente", "seed", "passo", "player_x", "alien_x", "alien_y", "n_mergulho"])
        w.writeheader()
        w.writerows(linhas)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.5))
    bins = np.arange(-0.5, 11.5, 1) #uma barra por casa da grelha
    for nome in NOMES:
        ax1.hist(pos[nome], bins=bins, density=True, histtype="step", linewidth=2, label=NOMES[nome])
    ax1.set_xlabel("Posição da nave (player_x)")
    ax1.set_ylabel("Fração do tempo de jogo")
    ax1.set_title("Onde está a nave durante o jogo")
    ax1.legend(fontsize=8)
    ax1.grid(alpha=0.3)
    t = np.arange(1, MAX_PASSOS + 1) / FPS #passos convertidos em segundos de jogo
    for nome in NOMES:
        ax2.plot(t, curvas[nome], linewidth=2, label=NOMES[nome])
    ax2.set_xlabel("Tempo de jogo (s)")
    ax2.set_ylabel("Vidas perdidas (média nas 20 seeds)")
    ax2.set_title("Quando se perdem as vidas")
    ax2.legend(fontsize=8)
    ax2.grid(alpha=0.3)
    fig.suptitle("Comportamento dos agentes nas 20 seeds de teste (100–119)")
    fig.tight_layout()
    fig.savefig("figuras/fig2_comportamento.png", dpi=150)

    print("\nvidas perdidas pelo agente otimizado:")
    for l in linhas:
        if l["agente"] == "heuristico_otimizado":
            print(l)

asyncio.run(main())