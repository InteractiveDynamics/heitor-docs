"""Sorteio dos projetos: hipercubo latino com semente e regras de recusa."""
import math
import random

# parâmetro: (mínimo, máximo, escala). Origem de cada faixa: o dossiê do explorador.
FAIXAS = {
    "raio": (0.05, 0.15, "linear"),  # m
    "largura": (0.04, 0.15, "linear"),  # m
    "massa": (10.0, 50.0, "linear"),  # kg, rover inteiro
    "entre_eixos": (0.45, 1.0, "linear"),  # m, frente a trás
    "cm": (0.05, 0.25, "linear"),  # m acima da linha dos eixos
    "torque": (0.1, 20.0, "log"),  # N·m por roda, limite do motor
}

# O de rover_rig.h; o centro de massa é o que o próprio banco calcula.
PRAGYAN = {"raio": 0.085, "largura": 0.069, "massa": 26.0, "entre_eixos": 0.68, "cm": 0.1406, "torque": 10.0}

RODA_REF_KG = 0.75  # estimativa do OmniLRS
FRACAO_MAX_RODAS = 0.40
VAO_EIXOS_REF = 0.3141  # menor distância entre eixos vizinhos no Pragyan, m
FOLGA_RODAS = 0.02


def hipercubo(n, semente, faixas=None):
    """n pontos; em cada eixo, um ponto em cada uma das n fatias iguais."""
    faixas = faixas or FAIXAS
    rng = random.Random(semente)
    colunas = {}
    for nome, (a, b, escala) in faixas.items():
        fatias = list(range(n))
        rng.shuffle(fatias)
        us = [(f + rng.random()) / n for f in fatias]
        if escala == "log":
            colunas[nome] = [a * (b / a) ** u for u in us]
        else:
            colunas[nome] = [a + (b - a) * u for u in us]
    return [{nome: colunas[nome][i] for nome in faixas} for i in range(n)]


def massa_roda(p):
    """kg por roda: cresce com a área lateral r·b (suposição; ver o dossiê)."""
    return RODA_REF_KG * p["raio"] * p["largura"] / (PRAGYAN["raio"] * PRAGYAN["largura"])


def recusa(p):
    """Motivo para nem simular, ou None."""
    if 6 * massa_roda(p) > FRACAO_MAX_RODAS * p["massa"]:
        return "rodas acima de 40 % da massa"
    if VAO_EIXOS_REF * p["entre_eixos"] / PRAGYAN["entre_eixos"] - 2 * p["raio"] < FOLGA_RODAS:
        return "rodas vizinhas a menos de 2 cm"
    return None


def arredondar(p):
    """Os dígitos que vão para o banco e para a tabela: os mesmos nos dois."""
    return {k: float(f"{v:.4g}") for k, v in p.items()}


def sortear(meta, semente):
    """Um hipercubo só, grande o bastante para sobrarem `meta` aceitos.

    Devolve (aceitos, recusados por motivo, tamanho do hipercubo). Todos os
    aceitos entram: cortar o excesso estragaria as fatias."""
    n = meta
    while True:
        aceitos, motivos = [], {}
        for p in map(arredondar, hipercubo(n, semente)):
            m = recusa(p)
            if m:
                motivos[m] = motivos.get(m, 0) + 1
            else:
                aceitos.append(p)
        if len(aceitos) >= meta:
            return aceitos, motivos, n
        n = max(n + 1, math.ceil(n * meta / max(len(aceitos), 1)))
