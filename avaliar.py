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
from agents.dummy_agent import DummyAgent
from agents.scripted_agent import ScriptedAgent
from agents.heuristic_agent import HeuristicAgent, PARAMS_DEFAULT
from config import SEEDS_TESTE, MAX_PASSOS, FPS

logging.getLogger().setLevel(logging.WARNING) #esconde a mensagem de cada acao

PORTA_BASE = 20000 #o servidor da seed s fica na porta 20000 + s

with open("resultados/melhores_params.json") as f:
    PARAMS_OTIM = json.load(f)["params"] #parametros encontrados no otimizar.py

AGENTES = [
    ("dummy", DummyAgent, None),
    ("scripted", ScriptedAgent, None),
    ("heuristico_inicial", HeuristicAgent, PARAMS_DEFAULT),
    ("heuristico_otimizado", HeuristicAgent, PARAMS_OTIM),
] #nome, classe e parametros de cada agente
METRICAS = ["score", "waves", "lives_lost", "passos"]

def ligar_servidores():
    procs = []
    for s in SEEDS_TESTE:
        cmd = [sys.executable, "-m", "server.server", "--seed", str(s), "--port", str(PORTA_BASE + s), "--fps", str(FPS)]
        procs.append(subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    time.sleep(3) #tempo para os servidores arrancarem
    return procs

async def jogar(classe, params, seed):
    uri = f"ws://localhost:{PORTA_BASE + seed}/ws"
    if params is None:
        agente = classe(server_uri=uri, seed=seed)
    else:
        agente = classe(server_uri=uri, seed=seed, params=params)
    passos = 0
    async with websockets.connect(uri) as ws:
        await ws.send(json.dumps({"client": "agent"}))
        async for msg in ws:
            data = json.loads(msg)
            if data.get("type") not in ("state", "update"):
                continue
            passos += 1
            if data.get("game_over") or passos >= MAX_PASSOS:
                return {"score": data["score"], "waves": data["wave"] - 1, "lives_lost": 3 - data["lives"], "passos": passos}
            agente.current_state = data
            acao = await agente.deliberate()
            if acao:
                await ws.send(json.dumps(acao))

async def main():
    os.makedirs("resultados", exist_ok=True)
    procs = ligar_servidores()
    linhas = []
    try:
        for nome, classe, params in AGENTES:
            res = await asyncio.gather(*[jogar(classe, params, s) for s in SEEDS_TESTE])
            for s, r in zip(SEEDS_TESTE, res):
                linhas.append({"agente": nome, "seed": s, **r})
            print(f"{nome} terminado: score medio={np.mean([r['score'] for r in res]):.1f}")
    finally:
        for p in procs:
            p.terminate()

    with open("resultados/avaliacao_teste.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["agente", "seed"] + METRICAS)
        w.writeheader()
        w.writerows(linhas)

    tabela = ["| Agente | Score (média ± dp) | Score min / max | Waves (média ± dp) | Lives lost (média ± dp) | Passos (média ± dp) |",
              "|---|---|---|---|---|---|"]
    for nome, _, _ in AGENTES:
        v = {m: np.array([l[m] for l in linhas if l["agente"] == nome]) for m in METRICAS}
        tabela.append(f"| {nome} | {v['score'].mean():.1f} ± {v['score'].std(ddof=1):.1f} | {v['score'].min()} / {v['score'].max()} "
                      f"| {v['waves'].mean():.2f} ± {v['waves'].std(ddof=1):.2f} | {v['lives_lost'].mean():.2f} ± {v['lives_lost'].std(ddof=1):.2f} "
                      f"| {v['passos'].mean():.0f} ± {v['passos'].std(ddof=1):.0f} |")
    with open("resultados/tabela_resumo.md", "w") as f:
        f.write("\n".join(tabela) + "\n")
    print("\n".join(tabela))

asyncio.run(main())
