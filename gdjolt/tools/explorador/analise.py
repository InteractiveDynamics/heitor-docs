"""Validade, frente de Pareto e sensibilidade (PRCC). Só biblioteca padrão."""
import math
import random

import amostragem as am

PARAMS = list(am.FAIXAS)
CORPOS = ("lua", "terra")
CELULA = 0.005  # m, a da varredura (rampa e plano)


def numerico(linhas):
    """Texto de CSV vira número; `id`, `falha` e vazio ficam como estão."""
    out = []
    for l in linhas:
        n = {}
        for k, v in l.items():
            try:
                n[k] = v if k in ("id", "falha") or v == "" else float(v)
            except (TypeError, ValueError):
                n[k] = v
        out.append(n)
    return out


# ---- validade ---------------------------------------------------------------

def motivo_descarte(l):
    if l["falha"]:
        return "simulação falhou"
    for c in CORPOS:
        if l[f"quebrou_plano_{c}"]:
            return "tombou ou explodiu no plano"
        if abs(l[f"carga_erro_{c}"]) > 0.02:
            return "carga fora de m·g em mais de 2 %"
        if l[f"afunda_{c}"] > 0.5 * l["raio"]:
            return "afunda mais de meio raio"
        if math.sqrt(2 * l["raio"] * max(l[f"afunda_{c}"], 0)) < 3 * CELULA:
            return "contato com menos de 3 células"
    return None


def validos(linhas):
    bons, fora = [], {}
    for l in linhas:
        m = motivo_descarte(l)
        if m:
            fora.setdefault(m, []).append(l["id"])
        else:
            bons.append(l)
    return bons, fora


# ---- Pareto -----------------------------------------------------------------

# Menos que isto é não ter a capacidade: rampa −1 é não andar nem no plano.
MINIMO = {"rampa_lua": 0, "rampa_terra": 0, "degrau_lua": 1, "degrau_terra": 1}


def frente(linhas, ganho, custos=("massa", "torque")):
    """Projetos que nenhum outro domina: ganho maior, custos menores. Quem não
    tem a capacidade fica de fora, senão o motor mais fraco sempre entraria."""
    linhas = [l for l in linhas if l[ganho] >= MINIMO.get(ganho, -math.inf)]

    def domina(a, b):
        ge = a[ganho] >= b[ganho] and all(a[c] <= b[c] for c in custos)
        return ge and (a[ganho] > b[ganho] or any(a[c] < b[c] for c in custos))

    f = [l for l in linhas if not any(domina(o, l) for o in linhas)]
    return sorted(f, key=lambda l: (l[ganho], l["massa"], l["torque"], l["id"]))


def melhores_que(linhas, ref):
    """Não perdem de `ref` em nenhuma das quatro medidas, nem em massa e torque."""
    return [l for l in linhas if l["id"] != ref["id"] and all(l[k] >= ref[k] for k in MINIMO)
            and all(l[c] <= ref[c] for c in ("massa", "torque"))]


# ---- escolha de subconjuntos (determinística) --------------------------------

def espalhados(linhas, n):
    """n linhas espalhadas pela rampa na Lua, dos piores aos melhores."""
    ls = sorted(linhas, key=lambda l: (l["rampa_lua"], l["id"]))
    if len(ls) <= n:
        return ls
    return [ls[round(i * (len(ls) - 1) / (n - 1))] for i in range(n)]


def para_convergencia(linhas, n):
    """Pragyan, os extremos de raio, massa e largura, e o resto da frente."""
    bons = validos(linhas)[0]
    ids, out = set(), []

    def poe(ls):
        for l in ls:
            if l["id"] not in ids and len(out) < n:
                ids.add(l["id"])
                out.append(l)

    poe([l for l in bons if l["id"] == "pragyan"])
    for k in ("raio", "massa", "largura"):
        ordem = sorted((l for l in bons if l["id"] != "pragyan"), key=lambda l: (l[k], l["id"]))
        if ordem:
            poe([ordem[0], ordem[-1]])
    poe(espalhados(frente(bons, "rampa_lua"), 5))
    poe(espalhados(bons, n))
    return out


# ---- PRCC -------------------------------------------------------------------

def postos(xs):
    """Postos com média nos empates."""
    ordem = sorted(range(len(xs)), key=lambda i: xs[i])
    out, i = [0.0] * len(xs), 0
    while i < len(xs):
        j = i
        while j + 1 < len(xs) and xs[ordem[j + 1]] == xs[ordem[i]]:
            j += 1
        for k in range(i, j + 1):
            out[ordem[k]] = (i + j) / 2 + 1
        i = j + 1
    return out


def inversa(m):
    n = len(m)
    a = [list(l) + [float(i == j) for j in range(n)] for i, l in enumerate(m)]
    for c in range(n):
        p = max(range(c, n), key=lambda i: abs(a[i][c]))
        if abs(a[p][c]) < 1e-12:
            raise ValueError("matriz singular")
        a[c], a[p] = a[p], a[c]
        d = a[c][c]
        a[c] = [v / d for v in a[c]]
        for i in range(n):
            if i != c and a[i][c]:
                f = a[i][c]
                a[i] = [v - f * w for v, w in zip(a[i], a[c])]
    return [l[n:] for l in a]


def prcc(colunas, y):
    """Correlação parcial de postos de cada coluna com y, dadas as outras:
    −P[i][y] / √(P[i][i]·P[y][y]), com P a inversa da matriz de correlação."""
    vs = [postos(c) for c in colunas] + [postos(y)]
    n = len(y)
    zs = []
    for v in vs:
        m = sum(v) / n
        s = math.sqrt(sum((x - m) ** 2 for x in v))
        if s == 0:
            raise ValueError("coluna constante")
        zs.append([(x - m) / s for x in v])
    P = inversa([[sum(a * b for a, b in zip(u, w)) for w in zs] for u in zs])
    return [-P[i][-1] / math.sqrt(P[i][i] * P[-1][-1]) for i in range(len(colunas))]


def prcc_com_intervalo(linhas, saida, params=PARAMS, semente=1, voltas=400):
    """{parâmetro: (valor, baixo, alto)}; intervalo de 95 % por reamostragem."""
    def calc(ls):
        return prcc([[l[p] for l in ls] for p in params], [l[saida] for l in ls])

    centro, rng, amostras = calc(linhas), random.Random(semente), []
    while len(amostras) < voltas:
        try:
            amostras.append(calc([linhas[rng.randrange(len(linhas))] for _ in linhas]))
        except ValueError:
            continue
    out = {}
    for i, p in enumerate(params):
        v = sorted(a[i] for a in amostras)
        out[p] = (centro[i], v[int(0.025 * voltas)], v[int(0.975 * voltas) - 1])
    return out
