import csv
import os
import matplotlib
matplotlib.use("Agg") #grava as figuras sem abrir janelas
import matplotlib.pyplot as plt

os.makedirs("figuras", exist_ok=True)

NOMES = {
    "dummy": "Dummy\n(trivial)",
    "scripted": "Scripted\n(simples)",
    "heuristico_inicial": "Heurístico\n(inicial)",
    "heuristico_otimizado": "Heurístico\n(otimizado)",
} #nome no csv e nome no grafico
FITNESS_INICIAL = 574.0 #score medio dos parametros iniciais nas seeds de treino, da verificacao do otimizar.py

def ler_csv(caminho):
    with open(caminho, encoding="utf-8") as f:
        return list(csv.DictReader(f))

aval = ler_csv("resultados/avaliacao_teste.csv")
hist = ler_csv("resultados/historico_otimizacao.csv")
agentes = list(NOMES.keys())

fig, axs = plt.subplots(1, 3, figsize=(14, 4.5))
metricas = [("score", "Game score"), ("waves", "Waves cleared"), ("lives_lost", "Lives lost")]
for ax, (m, titulo) in zip(axs, metricas):
    dados = [[float(l[m]) for l in aval if l["agente"] == a] for a in agentes]
    ax.boxplot(dados, showmeans=True)
    ax.set_xticks(range(1, len(agentes) + 1))
    ax.set_xticklabels([NOMES[a] for a in agentes])
    ax.set_title(titulo)
    ax.grid(axis="y", alpha=0.3)
fig.suptitle("Desempenho nas 20 seeds de teste (100–119)")
fig.tight_layout()
fig.savefig("figuras/fig3_comparacao.png", dpi=150)

g = [int(l["geracao"]) for l in hist]
melhor = [float(l["melhor"]) for l in hist]
media = [float(l["media"]) for l in hist]
pior = [float(l["pior"]) for l in hist]
teste = [float(l["score"]) for l in aval if l["agente"] == "heuristico_otimizado"]
media_teste = sum(teste) / len(teste) #score medio do agente otimizado nas seeds de teste

plt.figure(figsize=(7.5, 4.5))
plt.fill_between(g, pior, melhor, alpha=0.15, label="Intervalo pior–melhor da população")
plt.plot(g, melhor, "o-", label="Melhor indivíduo")
plt.plot(g, media, "s--", label="Média da população")
plt.axhline(FITNESS_INICIAL, color="gray", ls=":", label="Parâmetros iniciais (treino)")
plt.axhline(media_teste, color="green", ls="-.", label="Otimizado nas seeds de teste")
plt.xlabel("Geração")
plt.ylabel("Score médio nas 20 seeds de treino")
plt.title("Curva de aprendizagem da otimização evolutiva")
plt.legend(loc="lower right", fontsize=8)
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig("figuras/fig4_learning_curve.png", dpi=150)

print("figuras gravadas em figuras/")