import asyncio
import csv
import json
import logging
import os
import subprocess
import sys
import time
import numpy as np
import websockets
from agents.heuristic_agent import HeuristicAgent, PARAMS_DEFAULT
from config import SEEDS_TREINO, MAX_PASSOS, FPS, SEED_DEFAULT

logging.getLogger().setLevel(logging.WARNING) #esconde a mensagem de cada acao

PORTA_BASE = 8800 #o servidor da seed s fica na porta 8800 + s
N_POP = 8 #individuos por geracao
N_GER = 8 #numero de geracoes
N_ELITE = 2 #melhores que passam tal e qual para a geracao seguinte

LIMITES = {
    "dist_perigo": (0.5, 4.0),
    "altura_perigo": (1.0, 8.0),
    "peso_altura": (0.0, 2.0),
}
MARGENS = [0.5, 0.75, 1.0] #valores possiveis para margem_tiro

rng = np.random.default_rng(SEED_DEFAULT) #a otimizacao tambem e reprodutivel
cache = {} #o agente e deterministico, nao vale a pena repetir jogos

def ligar_servidores():
    procs = []
    for s in SEEDS_TREINO:
        cmd = [sys.executable, "-m", "server.server", "--seed", str(s), "--port", str(PORTA_BASE + s), "--fps", str(FPS)]
        procs.append(subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    time.sleep(3) #tempo para os servidores arrancarem
    return procs

async def jogar(params, seed):
    uri = f"ws://localhost:{PORTA_BASE + seed}/ws"
    agente = HeuristicAgent(server_uri=uri, seed=seed, params=params)
    passos = 0
    async with websockets.connect(uri) as ws:
        await ws.send(json.dumps({"client": "agent"}))
        async for msg in ws:
            data = json.loads(msg)
            if data.get("type") not in ("state", "update"):
                continue
            passos += 1
            if data.get("game_over") or passos >= MAX_PASSOS:
                return data["score"]
            agente.current_state = data
            acao = await agente.deliberate()
            if acao:
                await ws.send(json.dumps(acao))

async def fitness(params):
    chave = tuple(sorted(params.items()))
    if chave not in cache:
        scores = await asyncio.gather(*[jogar(params, s) for s in SEEDS_TREINO])
        cache[chave] = float(np.mean(scores))
    return cache[chave]

def aleatorio():
    p = {k: round(float(rng.uniform(a, b)), 2) for k, (a, b) in LIMITES.items()}
    p["margem_tiro"] = float(rng.choice(MARGENS))
    return p

def mutar(pai):
    filho = dict(pai)
    for k, (a, b) in LIMITES.items():
        novo = pai[k] + rng.normal(0, 0.15 * (b - a)) #ruido com 15% do tamanho do intervalo
        filho[k] = round(float(np.clip(novo, a, b)), 2)
    if rng.random() < 0.2:
        filho["margem_tiro"] = float(rng.choice(MARGENS))
    return filho

async def verificar():
    a = await asyncio.gather(*[jogar(PARAMS_DEFAULT, s) for s in SEEDS_TREINO])
    b = await asyncio.gather(*[jogar(PARAMS_DEFAULT, s) for s in SEEDS_TREINO])
    print("verificacao em paralelo:", "ok" if a == b else "DIFERENTE")
    print("scores com os parametros iniciais:", list(a))
    return a == b

async def main():
    os.makedirs("resultados", exist_ok=True)
    procs = ligar_servidores()
    try:
        if not await verificar():
            print("os jogos em paralelo nao sao reprodutiveis, a parar")
            return

        pop = [dict(PARAMS_DEFAULT)] + [aleatorio() for _ in range(N_POP - 1)]
        historico = []
        for g in range(N_GER):
            fits = [await fitness(p) for p in pop]
            ordem = np.argsort(fits)[::-1]
            pop = [pop[i] for i in ordem]
            fits = [fits[i] for i in ordem]
            historico.append([g, fits[0], float(np.mean(fits)), fits[-1]])
            print(f"geracao {g}: melhor={fits[0]:.1f} media={np.mean(fits):.1f} params={pop[0]}")
            elite = pop[:N_ELITE]
            filhos = [mutar(elite[int(rng.integers(N_ELITE))]) for _ in range(N_POP - N_ELITE)]
            pop = elite + filhos

        with open("resultados/historico_otimizacao.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["geracao", "melhor", "media", "pior"])
            w.writerows(historico)
        with open("resultados/melhores_params.json", "w") as f:
            json.dump({"params": pop[0], "fitness_treino": historico[-1][1]}, f, indent=2)
        print("melhores parametros:", pop[0])
    finally:
        for p in procs:
            p.terminate()

asyncio.run(main())