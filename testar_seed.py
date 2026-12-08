import asyncio
import json
import logging
import argparse
import websockets
from agents.dummy_agent import DummyAgent

logging.getLogger().setLevel(logging.WARNING) #esconde a mensagem de cada acao

async def jogar(seed, uri):
    agente = DummyAgent(server_uri=uri, seed=seed)
    passos = 0 #numero de estados recebidos
    async with websockets.connect(uri) as ws:
        await ws.send(json.dumps({"client": "agent"}))
        async for msg in ws:
            data = json.loads(msg)
            if data.get("type") not in ("state", "update"):
                continue
            passos += 1
            if data.get("game_over"):
                return data, passos
            agente.current_state = data
            acao = await agente.deliberate()
            if acao:
                await ws.send(json.dumps(acao))

parser = argparse.ArgumentParser()
parser.add_argument("--seed", type=int, default=42)
parser.add_argument("--uri", default="ws://localhost:8765/ws")
args = parser.parse_args()

estado, passos = asyncio.run(jogar(args.seed, args.uri))
print(f"seed={args.seed} score={estado['score']} waves={estado['wave'] - 1} lives_lost={3 - estado['lives']} passos={passos}")