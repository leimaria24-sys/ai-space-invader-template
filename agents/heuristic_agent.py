import asyncio
import argparse
from agents.base_agent import BaseAgent

WEST = {"action": "move", "direction": "WEST"}
EAST = {"action": "move", "direction": "EAST"}
SHOOT = {"action": "shoot"}

PARAMS_DEFAULT = {
    "dist_perigo": 1.5, #distancia horizontal a partir da qual um alien a mergulhar e perigoso
    "altura_perigo": 4.0, #so foge de aliens abaixo desta altura
    "peso_altura": 0.0, #0 escolhe o alvo so pela distancia horizontal, mais alto prefere aliens baixos
    "margem_tiro": 0.5, #diferenca maxima em x para disparar
}

class HeuristicAgent(BaseAgent):
    def __init__(self, *args, seed=None, params=None, **kwargs):
        super().__init__(*args, **kwargs) #agente deterministico, a seed nao e usada
        self.p = dict(PARAMS_DEFAULT)
        if params:
            self.p.update(params)

    def fugir(self, px, perigos, validas):
        melhor = None #melhor acao para fugir
        melhor_d = -1 #distancia ao perigo mais perto depois dessa acao
        for acao, passo in ((WEST, -1), (EAST, 1)):
            if acao not in validas:
                continue
            nx = px + passo
            d = min(abs(a["x"] - nx) for a in perigos)
            if d > melhor_d:
                melhor = acao
                melhor_d = d
        return melhor

    async def deliberate(self):
        s = self.current_state
        if not s or s.get("game_over"):
            return None

        validas = s.get("valid_actions", [])
        px = s["player_x"]
        vivos = [a for a in s["aliens"] if a["active"]]
        if not vivos:
            return None

        perigos = [a for a in vivos if a["is_diving"]
                   and a["y"] <= self.p["altura_perigo"]
                   and abs(a["x"] - px) <= self.p["dist_perigo"]]
        if perigos:
            acao = self.fugir(px, perigos, validas)
            if acao:
                return acao

        alvo = min(vivos, key=lambda a: abs(a["x"] - px) + self.p["peso_altura"] * a["y"])
        dx = alvo["x"] - px #positivo se o alvo esta a direita

        if abs(dx) <= self.p["margem_tiro"]:
            if SHOOT in validas:
                return SHOOT
            return None
        if dx > 0 and EAST in validas:
            return EAST
        if dx < 0 and WEST in validas:
            return WEST
        return None

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Heuristic agent")
    parser.add_argument("--seed", "-s", type=int, default=None)
    parser.add_argument("--uri", "-u", type=str, default="ws://localhost:8765/ws")
    args = parser.parse_args()
    asyncio.run(HeuristicAgent(server_uri=args.uri, seed=args.seed).run())