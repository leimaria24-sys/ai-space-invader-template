import asyncio
import json
import logging
import argparse
import websockets
from agents.dummy_agent import DummyAgent
from agents.scripted_agent import ScriptedAgent
from agents.heuristic_agent import HeuristicAgent

logging.getLogger().setLevel(logging.WARNING) #esconde a mensagem de cada acao

AGENTES = {"dummy": DummyAgent, "scripted": ScriptedAgent, "heuristico": HeuristicAgent} #nome do agente e a sua classe

async def jogar(classe, seed, uri, max_passos):
    agente = classe(server_uri=uri, seed=seed)
    passos = 0 #numero de estados recebidos
    ultimo = None #ultimo estado recebido
    async with websockets.connect(uri) as ws:
        await ws.send(json.dumps({"client": "agent"}))
        async for msg in ws:
            data = json.loads(msg)
            if data.get("type") not in ("state", "update"):
                continue
            passos += 1
            ultimo = data
            if data.get("game_over") or passos >= max_passos:
                return ultimo, passos
            agente.current_state = data
            acao = await agente.deliberate()
            if acao:
                await ws.send(json.dumps(acao))

parser = argparse.ArgumentParser()
parser.add_argument("--agente", default="dummy", choices=list(AGENTES.keys()))
parser.add_argument("--seed", type=int, default=42)
parser.add_argument("--max-passos", type=int, default=3000)
parser.add_argument("--uri", default="ws://localhost:8765/ws")
args = parser.parse_args()

estado, passos = asyncio.run(jogar(AGENTES[args.agente], args.seed, args.uri, args.max_passos))
print(f"agente={args.agente} seed={args.seed} score={estado['score']} waves={estado['wave'] - 1} lives_lost={3 - estado['lives']} passos={passos}")