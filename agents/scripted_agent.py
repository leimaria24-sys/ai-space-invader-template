import asyncio
import argparse
from agents.base_agent import BaseAgent

WEST = {"action": "move", "direction": "WEST"}
EAST = {"action": "move", "direction": "EAST"}
SHOOT = {"action": "shoot"}

class ScriptedAgent(BaseAgent):
    def __init__(self, *args, seed=None, **kwargs):
        super().__init__(*args, **kwargs) #agente deterministico, a seed nao e usada

    async def deliberate(self):
        s = self.current_state
        if not s or s.get("game_over"):
            return None

        validas = s.get("valid_actions", [])
        px = s["player_x"]
        vivos = [a for a in s["aliens"] if a["active"]]
        if not vivos:
            return None

        alvo = min(vivos, key=lambda a: abs(a["x"] - px)) #alien mais perto na horizontal
        dx = alvo["x"] - px #positivo se o alvo esta a direita

        if abs(dx) <= 0.5:
            if SHOOT in validas:
                return SHOOT
            return None
        if dx > 0 and EAST in validas:
            return EAST
        if dx < 0 and WEST in validas:
            return WEST
        return None

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scripted agent")
    parser.add_argument("--seed", "-s", type=int, default=None)
    parser.add_argument("--uri", "-u", type=str, default="ws://localhost:8765/ws")
    args = parser.parse_args()
    asyncio.run(ScriptedAgent(server_uri=args.uri, seed=args.seed).run())