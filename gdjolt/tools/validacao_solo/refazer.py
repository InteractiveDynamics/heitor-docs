#!/usr/bin/env python3
"""Compara o solo do gdjolt com três ensaios publicados de roda única. De gdjolt/:

    JOLT_ROOT=build/abi bash tools/build_probe.sh rover_probe
    python3 tools/validacao_solo/refazer.py

Grava dados/*.csv e o resumo.json da página. Cada simulação fica em
build/validacao/cache/, com o hash dos fontes C++: parar no meio e rodar de novo
retoma. Os pontos dos ensaios vêm de dados/ensaios.csv (ver ler_figuras.py).
Etapas, em ordem: comparacao, conferencia, ajuste, raio (--so escolhe).
"""
import argparse
import csv
import hashlib
import inspect
import json
import math
import os
import statistics as st
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))  # gdjolt/
DADOS = os.path.join(AQUI, "dados")
PAGINA = os.path.join(os.path.dirname(RAIZ), "gh-pages/src/components/DossieValidacaoSolo/resumo.json")
sys.path[:0] = [AQUI, os.path.join(RAIZ, "tools/explorador")]
import motor as mt
import solo as sl

CELULA = 0.005
ARO = 0.02       # m/s, velocidade da borda da roda: a do ensaio do Inotsume
ARO_ROVER = 0.1  # m/s, a do explorador
# Fixado antes de rodar.
CORTE_BOM, CORTE_RUIM, CORTE_SINAL = 0.30, 0.60, 0.25
PEQUENA = 0.05   # tração abaixo de 5 % da carga não tem erro percentual
QUEDA = 2.65     # kσ ∝ e^(−2,65·s), Inotsume eq. 2.32


class Motor(mt.Motor):
    """O motor do explorador, para o modo `roda` do banco."""

    def _rodar(self, args):
        import subprocess
        try:
            p = subprocess.run(self.comando + list(args), capture_output=True, timeout=self.tempo_limite)
            saida = json.loads(p.stdout)
        except subprocess.TimeoutExpired:
            return {"erro": "tempo", "detalhe": ""}
        except ValueError:
            return {"erro": "saida", "detalhe": p.stderr.decode(errors="replace")[-300:]}
        if p.returncode != 0 or not saida.get("equilibrio"):
            return {"erro": "equilibrio", "detalhe": saida}
        return {"saida": saida}


def ler(nome):
    with open(os.path.join(DADOS, nome), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def gravar(nome, linhas):
    campos = list(dict.fromkeys(k for l in linhas for k in l))
    tmp = os.path.join(DADOS, nome + ".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, campos, lineterminator="\n")
        w.writeheader()
        w.writerows([{k: (f"{v:.5g}" if isinstance(v, float) else v) for k, v in l.items()} for l in linhas])
    os.replace(tmp, os.path.join(DADOS, nome))


def fontes():
    with open(os.path.join(DADOS, "fontes.json"), encoding="utf-8") as f:
        return json.load(f)["fontes"]


def ensaios():
    out = []
    for l in ler("ensaios.csv"):
        out.append({**l, "carga_N": float(l["carga_N"]) if l["carga_N"] else None, "patinacao": float(l["patinacao"]),
                    "valor": float(l["valor"]), "leitura": float(l["leitura"]), "desvio": float(l["desvio"]) if l["desvio"] else None})
    return out


# ---- variantes de cada fonte --------------------------------------------------

def variantes(F):
    """{(fonte, variante): (solo, garra ou None)}. A `principal` vai para a régua."""
    V = {}
    for k, f in F.items():
        base = sl.para_bekker(f["solo"], f["largura"])
        V[k, "principal"] = (base, None)
        h = f.get("garra_altura", 0.010)
        teto = math.ceil(0.6 * 2 * math.pi * f["raio"] / h)
        V[k, "garra_teto"] = (base, (h, teto, "arco"))
        if "garra_numero" in f:
            V[k, "garra_real_arco"] = (base, (h, f["garra_numero"], "arco"))
            V[k, "garra_real_bekker"] = (base, (h, f["garra_numero"], "bekker"))
    m = V["mer", "principal"][0]
    V["mer", "K_do_autor"] = ({**m, "K": F["mer"]["solo"]["K_autor"]}, None)
    placa = [(float(l["largura_mm"]) / 1e3, float(l["afundamento_mm"]) / 1e3, float(l["pressao_Pa"])) for l in ler("placa_yoshida.csv")]
    n, k = sl.ajustar_placa(placa, F["yoshida"]["largura"])
    V["yoshida", "fig4"] = ({**V["yoshida", "principal"][0], "n": n, "k_c": 0.0, "k_phi": k}, None)
    return V


def argumentos(r, b, carga, s, solo, garra=None, aro=ARO, celula=CELULA):
    a = ["roda", f"--roda-raio={r:.6g}", f"--roda-largura={b:.6g}", f"--carga={carga:.6g}", f"--patinacao={s:.6g}",
         f"--speed={aro * (1 - s):.6g}", f"--cell={celula:.6g}"]
    a += [f"--solo-{o}={solo[k]:.7g}" for o, k in (("n", "n"), ("kc", "k_c"), ("kphi", "k_phi"), ("c", "c"), ("phi", "phi"), ("K", "K"))]
    if garra:
        a += [f"--garra-altura={garra[0]:.6g}", f"--garra-numero={garra[1]}", f"--garra-modelo={garra[2]}"]
    return a


class Banco:
    def __init__(self, processos):
        fontes_c = [os.path.join(RAIZ, p) for p in ("src/lunar_soil.h", "src/rover_rig.h", "src/lunar_terrain.h", "tools/rover_probe.cpp")]
        exe = os.path.join(RAIZ, "build/tools/rover_probe")
        if not os.path.exists(exe) or os.path.getmtime(exe) < max(map(os.path.getmtime, fontes_c)):
            raise SystemExit("rover_probe ausente ou mais antigo que os fontes. Rode:\n  JOLT_ROOT=build/abi bash tools/build_probe.sh rover_probe")
        self.motor = Motor([exe], os.path.join(RAIZ, "build/validacao/cache"), mt.hash_arquivos(fontes_c), tempo_limite=300)
        self.processos = processos

    def rodar(self, casos):
        """Lista de argumentos → lista de saídas. Falha para tudo, com o caso."""
        with ThreadPoolExecutor(self.processos) as ex:
            saidas = list(ex.map(self.motor.simular, casos))
        for a, r in zip(casos, saidas):
            if "erro" in r:
                raise SystemExit(f"falhou: rover_probe {' '.join(a)}\n{r}")
        return saidas


# ---- etapa 1: comparação --------------------------------------------------------

SAIDA = {"tracao": ("tracao_N", 1.0), "afundamento": ("afunda_m", 1000.0), "torque": ("torque_Nm", 1.0)}


def erro_ponto(e, modelo, carga):
    """Erro com sinal (modelo − ensaio), sobre a carga e percentual quando cabe."""
    d = modelo - e["valor"]
    l = {"erro": d, "erro_sobre_carga": d / carga if e["grandeza"] == "tracao" else "", "erro_pct": ""}
    if e["grandeza"] != "tracao" or abs(e["valor"]) > PEQUENA * carga:
        l["erro_pct"] = 100 * d / abs(e["valor"])
    l["sinal_trocado"] = int(e["valor"] * modelo < 0)
    l["dentro_da_incerteza"] = int(abs(d) <= e["leitura"] + (e["desvio"] or 0))
    return l


def comparar(banco, F, E, V):
    tarefas = []
    for (fonte, var), (solo, garra) in V.items():
        f = F[fonte]
        for e in E:
            if e["fonte"] != fonte:
                continue
            # A Fig. 5 de Yoshida não diz a carga: compara com as duas.
            for carga in ([e["carga_N"]] if e["carga_N"] else f["cargas"]):
                tarefas.append((fonte, var, e, carga, argumentos(f["raio"], f["largura"], carga, e["patinacao"], solo, garra)))
    saidas = banco.rodar([t[4] for t in tarefas])
    linhas = []
    for (fonte, var, e, carga, args), r in zip(tarefas, saidas):
        campo, escala = SAIDA[e["grandeza"]]
        m = r[campo] * escala
        linhas.append({"fonte": fonte, "variante": var, "grandeza": e["grandeza"], "carga_N": carga, "patinacao": e["patinacao"],
                       "ensaio": e["valor"], "leitura": e["leitura"], "desvio": e["desvio"] or "", "modelo": m, **erro_ponto(e, m, carga),
                       "na_regua": int(e["carga_N"] is not None and e["grandeza"] != "torque"), "comando": "rover_probe " + " ".join(args)})
    gravar("comparacao.csv", linhas)
    return linhas


def veredito(pcts, trocas, total):
    m = st.median(pcts) / 100
    if m > CORTE_RUIM or trocas > CORTE_SINAL * total:
        return "não serve"
    return "serve para número" if m <= CORTE_BOM else "serve para comparar"


def resumir(linhas):
    out = []
    for fonte, var, g in dict.fromkeys((l["fonte"], l["variante"], l["grandeza"]) for l in linhas):
        L = [l for l in linhas if (l["fonte"], l["variante"], l["grandeza"]) == (fonte, var, g)]
        p = [abs(l["erro_pct"]) for l in L if l["erro_pct"] != ""]
        trocas = sum(l["sinal_trocado"] for l in L)
        out.append({"fonte": fonte, "variante": var, "grandeza": g, "pontos": len(L), "erro_pct_mediano": st.median(p),
                    "erro_pct_min": min(l["erro_pct"] for l in L if l["erro_pct"] != ""), "erro_pct_max": max(l["erro_pct"] for l in L if l["erro_pct"] != ""),
                    "vies": st.median(l["erro"] for l in L), "erro_mediano": st.median(abs(l["erro"]) for l in L),
                    "erro_sobre_carga": st.median(abs(l["erro_sobre_carga"]) for l in L) if g == "tracao" else "",
                    "sinal_trocado": trocas, "dentro_da_incerteza": sum(l["dentro_da_incerteza"] for l in L),
                    "veredito": veredito(p, trocas, len(L)) if L[0]["na_regua"] else "fora da régua"})
    gravar("resumo_erros.csv", out)
    return out


FAIXAS_S = ((0.0, 0.2), (0.2, 0.5), (0.5, 1.0))


def por_faixa(linhas):
    """Mediana do erro com sinal por faixa de patinação, só na variante principal."""
    out = []
    for fonte in dict.fromkeys(l["fonte"] for l in linhas):
        for g in ("tracao", "afundamento"):
            for a, b in FAIXAS_S:
                L = [l for l in linhas if (l["fonte"], l["variante"], l["grandeza"]) == (fonte, "principal", g) and a <= l["patinacao"] < b]
                if L:
                    out.append({"fonte": fonte, "grandeza": g, "de": a, "ate": b, "pontos": len(L), "erro": st.median(l["erro"] for l in L),
                                "erro_pct": st.median(l["erro_pct"] for l in L if l["erro_pct"] != ""),
                                "razao_min": min(l["modelo"] / l["ensaio"] for l in L)})
    gravar("faixas.csv", out)
    return out


def alcance():
    """Carga por roda (média, m·g/6) e patinação no limite da rampa, no explorador."""
    with open(os.path.join(RAIZ, "tools/explorador/dados/projetos.csv"), encoding="utf-8") as f:
        L = list(csv.DictReader(f))
    lua, terra = ([float(l["massa"]) * g / 6 for l in L] for g in (1.62, 9.81))
    return {"projetos": len(L), "lua_min": min(lua), "lua_max": max(lua), "terra_dentro": sum(24.5 <= w <= 135 for w in terra),
            "lua_dentro": sum(24.5 <= w <= 135 for w in lua), "patina_limite_lua": st.median(float(l["patina_limite_lua"]) for l in L if l["patina_limite_lua"])}


# ---- etapa 2: conferência ---------------------------------------------------------

def conferir(banco, F, V):
    """Banco contra a integral, contra ele mesmo (célula e velocidade), sem o
    retorno elástico, e a integral contra a curva que Inotsume publicou."""
    casos = [(f, W, s) for f in F for W in F[f]["cargas"][-1:] for s in (0.1, 0.2, 0.4, 0.6, 0.8)]
    arg = lambda c, **k: argumentos(F[c[0]]["raio"], F[c[0]]["largura"], c[1], c[2], V[c[0], "principal"][0], **k)
    base = banco.rodar([arg(c) for c in casos])
    fina = banco.rodar([arg(c, celula=CELULA / 2) for c in casos])
    rapida = banco.rodar([arg(c, aro=ARO_ROVER) for c in casos])
    linhas = []
    for c, a, f, v in zip(casos, base, fina, rapida):
        fo, (solo, _) = F[c[0]], V[c[0], "principal"]
        z, dp, _ = sl.equilibrio(c[1], c[2], fo["raio"], fo["largura"], solo)
        z0, dp0, _ = sl.equilibrio(c[1], c[2], fo["raio"], fo["largura"], solo, elastico=1e13)
        linhas.append({"fonte": c[0], "carga_N": c[1], "patinacao": c[2], "tracao_banco": a["tracao_N"], "tracao_conta": float(dp[0]),
                       "tracao_celula_fina": f["tracao_N"], "tracao_aro_0_1": v["tracao_N"], "tracao_sem_elastico": float(dp0[0]),
                       "afunda_banco": a["afunda_m"] * 1e3, "afunda_conta": float(z[0]) * 1e3, "afunda_celula_fina": f["afunda_m"] * 1e3,
                       "afunda_aro_0_1": v["afunda_m"] * 1e3, "afunda_sem_elastico": float(z0[0]) * 1e3})
    gravar("conferencia.csv", linhas)
    # A curva tracejada do Inotsume: pico da pressão adiantado e rigidez pelo
    # menor lado do contato. a1, a2 e θr ele não publica: procuro os três.
    ref = {g: np.array([(float(l["patinacao"]), float(l["valor"])) for l in ler("curva_autor_andy2.csv") if l["grandeza"] == g])
           for g in ("tracao", "afundamento")}
    s = np.array([0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9])
    dp_a, z_a = (np.interp(s, *ref[g].T) for g in ("tracao", "afundamento"))
    f, solo = F["andy2"], V["andy2", "principal"][0]
    conta = lambda x, menor: sl.equilibrio(66.2, s, f["raio"], f["largura"], solo, tm=(x[0], x[1]), tr=min(x[2], 0), menor=menor)
    autor = {}
    for menor in (False, True):
        custo = lambda x: float(np.sum(((conta(x, menor)[1] - dp_a) / 66.2) ** 2 + ((conta(x, menor)[0] * 1e3 - z_a) / 5) ** 2))
        x, _ = nelder_mead(custo, [0.4, 0.2, -0.2], 0.1)
        z, dp, _ = conta(x, menor)
        autor["menor_lado" if menor else "largura"] = {
            "a1": x[0], "a2": x[1], "theta_r": min(x[2], 0), "tracao_rms_N": float(np.sqrt(np.mean((dp - dp_a) ** 2))),
            "afunda_rms_mm": float(np.sqrt(np.mean((z * 1e3 - z_a) ** 2)))}
    return {"linhas": linhas, "autor": autor}


# ---- etapa 3: ajuste ----------------------------------------------------------------

def nelder_mead(f, x0, passo, voltas=160):
    n = len(x0)
    X = [np.array(x0, float)] + [np.array(x0, float) + passo * np.eye(n)[i] for i in range(n)]
    Y = [f(x) for x in X]
    for _ in range(voltas):
        o = np.argsort(Y)
        X, Y = [X[i] for i in o], [Y[i] for i in o]
        if Y[-1] - Y[0] < 1e-10:
            break
        c = np.mean(X[:-1], 0)
        r = c + (c - X[-1])
        yr = f(r)
        if yr < Y[0]:
            e = c + 2 * (c - X[-1])
            ye = f(e)
            X[-1], Y[-1] = (e, ye) if ye < yr else (r, yr)
        elif yr < Y[-2]:
            X[-1], Y[-1] = r, yr
        else:
            d = c + 0.5 * ((r if yr < Y[-1] else X[-1]) - c)
            yd = f(d)
            if yd < min(yr, Y[-1]):
                X[-1], Y[-1] = d, yd
            else:
                X = [X[0]] + [X[0] + 0.5 * (x - X[0]) for x in X[1:]]
                Y = [Y[0]] + [f(x) for x in X[1:]]
    i = int(np.argmin(Y))
    return X[i], Y[i]


def mudar(solo, x, s):
    """Simples: x = ln dos multiplicadores de rigidez e de K. Flexível: mais a
    queda da rigidez e o crescimento de K com a patinação, como Inotsume."""
    x = np.clip(np.concatenate([x, np.zeros(4 - len(x))]), -6, 6)
    return x[0] - x[2] * s, x[1] + x[3] * s


def prever(F, V, fonte, x, pts):
    """Modelo mudado, em cada ponto (tração em N ou afundamento em mm)."""
    f, solo = F[fonte], V[fonte, "principal"][0]
    y = np.empty(len(pts))
    for W in sorted({p["carga_N"] for p in pts}):
        i = [k for k, p in enumerate(pts) if p["carga_N"] == W]
        s = np.array([pts[k]["patinacao"] for k in i])
        lk, lK = mudar(solo, x, s)
        z, dp, _ = sl.equilibrio(W, s, f["raio"], f["largura"], {**solo, "K": solo["K"] * np.exp(lK) * np.ones(len(s))}, mk=np.exp(lk))
        y[i] = [d if pts[k]["grandeza"] == "tracao" else 1e3 * a for k, a, d in zip(i, z, dp)]
    return y


def residuos(F, V, fonte, x, pts):
    """Tração sobre a carga; afundamento sobre o afundamento mediano medido."""
    zt = st.median(p["valor"] for p in pts if p["grandeza"] == "afundamento") if any(p["grandeza"] == "afundamento" for p in pts) else 1
    return np.array([(y - p["valor"]) / (p["carga_N"] if p["grandeza"] == "tracao" else zt) for y, p in zip(prever(F, V, fonte, x, pts), pts)])


def ajustar(F, V, fonte, pts, n):
    x, _ = nelder_mead(lambda x: float(np.sum(residuos(F, V, fonte, x, pts) ** 2) + 1e-4 * np.sum(np.square(x))), [0.0] * n, 0.5)
    return x


def erros(F, V, fonte, x, pts):
    """(erro mediano da tração / carga, erro mediano do afundamento em %), em %."""
    y = prever(F, V, fonte, x, pts)
    t = [100 * abs(a - p["valor"]) / p["carga_N"] for a, p in zip(y, pts) if p["grandeza"] == "tracao"]
    z = [100 * abs(a - p["valor"]) / p["valor"] for a, p in zip(y, pts) if p["grandeza"] == "afundamento"]
    return (st.median(t) if t else ""), (st.median(z) if z else "")


def _linha(prova, modelo, treino, teste, x, et, ez, n_treino, n_teste):
    x = list(x) + [0.0] * (4 - len(x))
    return {"prova": prova, "modelo": modelo, "ajustado_em": treino, "testado_em": teste, "pontos_ajuste": n_treino, "pontos_teste": n_teste,
            "mult_rigidez": math.exp(x[0]), "mult_K": math.exp(x[1]), "queda_rigidez": x[2], "cresce_K": x[3],
            "erro_tracao_pct_carga": et, "erro_afunda_pct": ez}


def _ajuste_da_fonte(args):
    """Tudo que se ajusta em uma fonte com um dos modelos. Roda num processo."""
    F, V, k, P, nome, n = args
    linhas = []
    x = ajustar(F, V, k, P, n)
    linhas.append(_linha("mesmos pontos", nome, k, k, x, *erros(F, V, k, x, P), len(P), len(P)))
    # 1. Uma patinação de fora por vez.
    fora = []
    for s in sorted({p["patinacao"] for p in P}):
        T, G = [p for p in P if p["patinacao"] != s], [p for p in P if p["patinacao"] == s]
        fora += zip(G, prever(F, V, k, ajustar(F, V, k, T, n), G))
    t = [100 * abs(y - p["valor"]) / p["carga_N"] for p, y in fora if p["grandeza"] == "tracao"]
    z = [100 * abs(y - p["valor"]) / p["valor"] for p, y in fora if p["grandeza"] == "afundamento"]
    linhas.append(_linha("uma patinação de fora", nome, k, k, x, st.median(t), st.median(z) if z else "", len(P) - 1, len(fora)))
    # Patinação baixa prevê a alta?
    T, G = [p for p in P if p["patinacao"] <= 0.4], [p for p in P if p["patinacao"] > 0.4]
    xs = ajustar(F, V, k, T, n)
    linhas.append(_linha("patinação até 0,4 prevê o resto", nome, k, k, xs, *erros(F, V, k, xs, G), len(T), len(G)))
    # 2. Uma carga prevê a outra.
    for a, b in (F[k]["cargas"], F[k]["cargas"][::-1]) if len(F[k]["cargas"]) == 2 else ():
        T, G = [p for p in P if p["carga_N"] == a], [p for p in P if p["carga_N"] == b]
        xs = ajustar(F, V, k, T, n)
        linhas.append(_linha("outra carga", nome, f"{k} {a:g} N", f"{k} {b:g} N", xs, *erros(F, V, k, xs, G), len(T), len(G)))
    return x, linhas


def etapa_ajuste(F, V, E, processos):
    """Só refaz a conta se um dado, o solo.py ou uma função do ajuste mudou."""
    funcoes = (nelder_mead, mudar, prever, residuos, ajustar, erros, _linha, _ajuste_da_fonte, variantes)
    chave = mt.hash_arquivos([os.path.join(AQUI, a) for a in ("solo.py", "dados/ensaios.csv", "dados/fontes.json", "dados/placa_yoshida.csv")])
    chave += hashlib.sha256("".join(map(inspect.getsource, funcoes)).encode()).hexdigest()
    guarda = os.path.join(RAIZ, "build/validacao/ajuste.json")
    if os.path.exists(guarda):
        with open(guarda, encoding="utf-8") as f:
            g = json.load(f)
        if g["chave"] == chave:
            gravar("ajuste.csv", g["linhas"])
            return g["linhas"]
    pts = {k: [e for e in E if e["fonte"] == k and e["carga_N"] and e["grandeza"] != "torque"] for k in F}
    linhas = [_linha("sem ajuste", "original", "-", k, [0.0], *erros(F, V, k, np.zeros(2), pts[k]), 0, len(pts[k])) for k in F]
    tarefas = [(F, V, k, pts[k], nome, n) for k in F for nome, n in (("simples", 2), ("flexivel", 4))]
    with ProcessPoolExecutor(processos) as ex:
        X = {}
        for t, (x, l) in zip(tarefas, ex.map(_ajuste_da_fonte, tarefas)):
            X[t[2], t[4]] = x
            linhas += l
    # 3. O ajuste de uma fonte em outra.
    for a in F:
        for b in F:
            if a != b:
                for nome in ("simples", "flexivel"):
                    linhas.append(_linha("outro ensaio", nome, a, b, X[a, nome], *erros(F, V, b, X[a, nome], pts[b]), len(pts[a]), len(pts[b])))
    gravar("ajuste.csv", linhas)
    os.makedirs(os.path.dirname(guarda), exist_ok=True)
    with open(guarda + ".tmp", "w", encoding="utf-8") as f:
        json.dump({"chave": chave, "linhas": linhas}, f)
    os.replace(guarda + ".tmp", guarda)
    return linhas


# ---- etapa 4: raio ---------------------------------------------------------------------

LRV = {"n": 1.0, "k_c": 1.4e3, "k_phi": 8.2e5, "c": 170.0, "phi": 35.0, "K": 0.0178}  # SoilParams de lunar_soil.h
RAIOS = (0.05, 0.075, 0.10, 0.125, 0.15)
CARGAS_LUA = (3.0, 7.0, 9.0, 13.0)
LARGURA = 0.069


def etapa_raio(banco):
    casos, args = [], []
    for W in CARGAS_LUA:
        for s in (0.2, 0.4, 0.65):
            for r in RAIOS:
                for var, f in (("atual", 1.0), ("amolecido", math.exp(-QUEDA * s))):
                    q = {**LRV, "k_c": LRV["k_c"] * f, "k_phi": LRV["k_phi"] * f}
                    casos.append((W, s, r, var))
                    args.append(argumentos(r, LARGURA, W, s, q, aro=ARO_ROVER, celula=CELULA / 2))
    linhas = [{"carga_N": W, "patinacao": s, "raio_m": r, "solo": var, "tracao_N": o["tracao_N"], "tracao_sobre_carga": o["tracao_N"] / W,
               "afunda_mm": o["afunda_m"] * 1e3} for (W, s, r, var), o in zip(casos, banco.rodar(args))]
    # Retorno elástico e amortecimento não têm medida por trás: a integral, sem os dois.
    for W in CARGAS_LUA:
        for s in (0.2, 0.4, 0.65):
            for r in RAIOS:
                z, dp, _ = sl.equilibrio(W, s, r, LARGURA, LRV, elastico=1e13)
                linhas.append({"carga_N": W, "patinacao": s, "raio_m": r, "solo": "sem_numericos", "tracao_N": float(dp[0]),
                               "tracao_sobre_carga": float(dp[0]) / W, "afunda_mm": float(z[0]) * 1e3})
    gravar("raio.csv", linhas)
    return linhas


# As faixas do explorador, em volta do Pragyan (26 kg na Lua, por seis rodas).
PRAGYAN = {"raio": 0.085, "largura": 0.069, "massa": 26.0}
FAIXAS = {"raio": (0.05, 0.15), "largura": (0.04, 0.15), "massa": (10.0, 50.0)}


def etapa_alavancas(banco):
    """Quanto a tração/carga muda se um parâmetro percorre a faixa do explorador
    e os outros ficam no Pragyan. No banco, menos a versão sem termos numéricos."""
    casos = [(var, s, nome, v) for var in ("atual", "amolecido", "sem_numericos") for s in (0.2, 0.4, 0.65) for nome in FAIXAS for v in FAIXAS[nome]]
    y, args = {}, {}
    for c in casos:
        var, s, nome, v = c
        p = {**PRAGYAN, nome: v}
        W = p["massa"] * 1.62 / 6
        if var == "sem_numericos":
            y[c] = float(sl.equilibrio(W, s, p["raio"], p["largura"], LRV, elastico=1e13)[1][0]) / W
        else:
            f = math.exp(-QUEDA * s) if var == "amolecido" else 1.0
            args[c] = (W, argumentos(p["raio"], p["largura"], W, s, {**LRV, "k_c": LRV["k_c"] * f, "k_phi": LRV["k_phi"] * f}, aro=ARO_ROVER))
    for (c, (W, _)), o in zip(args.items(), banco.rodar([a for _, a in args.values()])):
        y[c] = o["tracao_N"] / W
    linhas = []
    for var, s, nome, v in casos:
        if v == FAIXAS[nome][0]:
            a, b = y[var, s, nome, v], y[var, s, nome, FAIXAS[nome][1]]
            linhas.append({"solo": var, "patinacao": s, "parametro": nome, "de": v, "ate": FAIXAS[nome][1], "no_minimo": a, "no_maximo": b, "ganho": b - a})
    gravar("alavancas.csv", linhas)
    return linhas


def etapa_amortecimento(banco):
    """damp_shear cresce com a velocidade: a mesma roda do Pragyan, na Lua, com a
    borda na velocidade do explorador e dez vezes mais devagar."""
    casos = [(W, s) for W in (3.0, 7.0, 13.0) for s in (0.2, 0.4, 0.65)]
    arg = lambda c, aro: argumentos(PRAGYAN["raio"], PRAGYAN["largura"], c[0], c[1], LRV, aro=aro)
    R = banco.rodar([arg(c, aro) for c in casos for aro in (ARO_ROVER, ARO_ROVER / 10)])
    linhas = []
    for (W, s), a, b in zip(casos, R[::2], R[1::2]):
        z, dp, _ = sl.equilibrio(W, s, PRAGYAN["raio"], PRAGYAN["largura"], LRV)
        linhas.append({"carga_N": W, "patinacao": s, "aro_0_1": a["tracao_N"] / W, "aro_0_01": b["tracao_N"] / W, "conta_sem_amortecimento": float(dp[0]) / W,
                       "excesso_pct": 100 * (a["tracao_N"] / b["tracao_N"] - 1)})
    gravar("amortecimento.csv", linhas)
    return linhas


def resumir_raio(linhas, alavancas):
    """A conclusão do explorador resiste? Uma contagem para cada solo."""
    out = {}
    for var in ("atual", "amolecido", "sem_numericos"):
        L = [l for l in linhas if l["solo"] == var]
        casos = sorted({(l["carga_N"], l["patinacao"]) for l in L})
        curvas = [[l["tracao_sobre_carga"] for l in sorted(L, key=lambda l: l["raio_m"]) if (l["carga_N"], l["patinacao"]) == c] for c in casos]
        A = [l for l in alavancas if l["solo"] == var]
        primeiro = [max((l for l in A if l["patinacao"] == s), key=lambda l: abs(l["ganho"]))["parametro"] for s in (0.2, 0.4, 0.65)]
        out[var] = {"casos": len(casos), "crescem_com_o_raio": sum(all(b > a for a, b in zip(c, c[1:])) for c in curvas),
                    "ganho_min": min(c[-1] - c[0] for c in curvas), "ganho_max": max(c[-1] - c[0] for c in curvas), "maior_alavanca": primeiro}
    return out


def curvas_do_modelo(banco, F, V):
    """Curva lisa do modelo, para o gráfico."""
    S = (0.0, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)
    casos = [(k, v, W, s) for k, v in V if v in ("principal", "fig4", "K_do_autor", "garra_teto") for W in F[k]["cargas"] for s in S
             if s <= (0.6 if k == "mer" else 0.9)]
    R = banco.rodar([argumentos(F[k]["raio"], F[k]["largura"], W, s, *V[k, v]) for k, v, W, s in casos])
    return [{"fonte": k, "variante": v, "carga_N": W, "patinacao": s, "tracao": round(o["tracao_N"], 3), "afundamento": round(o["afunda_m"] * 1e3, 3)}
            for (k, v, W, s), o in zip(casos, R)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--so", choices=("comparacao", "conferencia", "ajuste", "raio"))
    ap.add_argument("--processos", type=int, default=min(6, os.cpu_count() or 1))
    a = ap.parse_args()
    F, E = fontes(), ensaios()
    V, banco = variantes(F), Banco(a.processos)
    quer = lambda e: a.so in (None, e)
    R = {}
    if quer("comparacao"):
        linhas = comparar(banco, F, E, V)
        R["erros"] = resumir(linhas)
        for l in R["erros"]:
            print(f"{l['fonte']:8s} {l['variante']:18s} {l['grandeza']:12s} erro mediano {l['erro_pct_mediano']:6.1f} % "
                  f"({l['erro_pct_min']:+.0f} a {l['erro_pct_max']:+.0f})  sinal trocado {l['sinal_trocado']}/{l['pontos']}  {l['veredito']}")
    if quer("conferencia"):
        R["conferencia"] = conferir(banco, F, V)
        c = R["conferencia"]["linhas"]
        print("banco − conta, tração: no máximo %.2f N;" % max(abs(l["tracao_banco"] - l["tracao_conta"]) for l in c),
              "célula 2,5 mm: %.2f N" % max(abs(l["tracao_banco"] - l["tracao_celula_fina"]) for l in c))
        print("curva do Inotsume:", json.dumps(R["conferencia"]["autor"]))
    if quer("ajuste"):
        R["ajuste"] = etapa_ajuste(F, V, E, a.processos)
        print("ajuste:", len(R["ajuste"]), "linhas em dados/ajuste.csv")
    if quer("raio"):
        R["raio"] = etapa_raio(banco)
        R["alavancas"] = etapa_alavancas(banco)
        R["amortecimento"] = etapa_amortecimento(banco)
        R["raio_resumo"] = resumir_raio(R["raio"], R["alavancas"])
        print("raio:", json.dumps(R["raio_resumo"], ensure_ascii=False))
    print(f"simulações novas: {banco.motor.feitas}; do cache: {banco.motor.do_cache}")
    if a.so is None:
        R["faixas"] = por_faixa(linhas)
        R["alcance"] = alcance()
        base = {l["testado_em"]: l["erro_tracao_pct_carga"] for l in R["ajuste"] if l["prova"] == "sem ajuste"}
        fora = [l for l in R["ajuste"] if l["prova"] == "outro ensaio"]
        R["transferencia"] = {"total": len(fora), "pioram": int(sum(l["erro_tracao_pct_carga"] > base[l["testado_em"]] for l in fora))}
        R["ensaios"] = E
        R["curvas"] = curvas_do_modelo(banco, F, V)
        R["solos"] = {f"{k}/{v}": q for (k, v), (q, _) in V.items() if v in ("principal", "fig4", "K_do_autor")}
        R["fontes"] = {k: {c: f[c] for c in ("nome", "referencia", "link", "onde", "solo_nome", "raio", "largura", "cargas", "garras")} for k, f in F.items()}
        R["regua"] = {"bom": CORTE_BOM, "ruim": CORTE_RUIM, "sinal": CORTE_SINAL}
        arred = lambda o: ({k: arred(v) for k, v in o.items()} if isinstance(o, dict) else [arred(v) for v in o] if isinstance(o, list)
                           else float(f"{o:.5g}") if isinstance(o, float) else o)
        R["raio"] = [l for l in R["raio"] if l["carga_N"] == 7.0]  # a página só desenha a carga do Pragyan; o resto está no CSV
        os.makedirs(os.path.dirname(PAGINA), exist_ok=True)
        with open(PAGINA, "w", encoding="utf-8") as f:
            json.dump(arred(R), f, ensure_ascii=False, separators=(",", ":"))
            f.write("\n")
        print("resumo da página:", os.path.relpath(PAGINA, os.path.dirname(RAIZ)))


if __name__ == "__main__":
    main()
