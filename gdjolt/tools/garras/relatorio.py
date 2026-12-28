#!/usr/bin/env python3
"""Refaz tabelas e gráficos do relatório a partir de dados/*.csv, sem simular.

    python3 tools/garras/relatorio.py       # de gdjolt/

Regrava, em results/garras/, os SVG, o resumo.json e os trechos do README.md
entre <!-- auto:nome --> e <!-- /auto -->. O resto do README é escrito à mão.
"""
import csv
import json
import os
import re
import statistics
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import refazer as rf
from refazer import analise as an
import graficos as gr

SAIDA = os.path.join(rf.RAIZ, "results/garras")
MIN_PRCC = 40
NOMES = {
    "garra": "garra (`arco`)", "bekker": "garra (`bekker`)", "garra8": "garra de 8 mm em todos", "garra_piso": "garra + motor, piso",
    "garra_teto": "garra + motor, teto", "piso": "só motor, piso", "teto": "só motor, teto",
}


def ler(nome):
    try:
        with open(os.path.join(rf.DADOS, nome), encoding="utf-8") as f:
            return an.numerico(list(csv.DictReader(f)))
    except FileNotFoundError:
        return []


def spearman(x, y):
    a, b = an.postos(x), an.postos(y)
    ma, mb = statistics.mean(a), statistics.mean(b)
    sab = sum((p - ma) * (q - mb) for p, q in zip(a, b))
    return sab / (sum((p - ma) ** 2 for p in a) * sum((q - mb) ** 2 for q in b)) ** 0.5


def dez_melhores(pares, k):
    return {p["id"] for p in sorted(pares, key=lambda p: (-p[f"rampa_{k}"], -p[f"degrau_{k}"], p["id"]))[:10]}


def parear(fase, corpo, ontem):
    """Projetos válidos nos dois dias, e os que ficaram fora com o motivo."""
    pares, fora = [], []
    for l in ler(f"{fase}_{corpo}.csv"):
        if l["falha"] or l["invalido"]:
            fora.append((l["id"], l["falha"] or l["invalido"]))
            continue
        o = ontem[l["id"]]
        pares.append({**{k: o[k] for k in rf.am.FAIXAS}, "id": l["id"], "rampa_a": o[f"rampa_{corpo}"], "degrau_a": o[f"degrau_{corpo}"],
                      "rampa_b": l["rampa"], "degrau_b": l["degrau"], "massa_total": l["massa_total"]})
    return pares, fora


def comparar(pares, corpo):
    n = len(pares)
    out = {"n": n}
    for m in ("rampa", "degrau"):
        d = [p[f"{m}_b"] - p[f"{m}_a"] for p in pares]
        q = statistics.quantiles(d, n=4) if n > 3 else [min(d), statistics.median(d), max(d)]
        out[m] = {"spearman": spearman([p[f"{m}_a"] for p in pares], [p[f"{m}_b"] for p in pares]),
                  "ganho_mediano": statistics.median(d), "ganho_min": min(d), "ganho_max": max(d), "ganho_q1": q[0], "ganho_q3": q[2]}
    inv = tot = 0
    for i, p in enumerate(pares):
        for q in pares[i + 1:]:
            da, db = p["rampa_a"] - q["rampa_a"], p["rampa_b"] - q["rampa_b"]
            if abs(da) >= 2:
                tot += 1
                inv += abs(db) >= 2 and da * db < 0
    out["pares_2_graus"], out["invertidos"] = tot, inv
    out["continuam_no_top10"] = len(dez_melhores(pares, "a") & dez_melhores(pares, "b"))
    out["prcc"] = {}
    g = rf.ontem.CORPOS[corpo]
    folga = [p for p in pares if p["torque"] / (p["massa"] * g / 6 * p["raio"]) > 0.6]
    for nome, ls in (("todos", pares), ("motor_de_sobra", folga)):
        out["prcc"][nome] = {"n": len(ls)}
        if len(ls) < (MIN_PRCC if nome == "todos" else 25):
            continue
        for k in ("rampa_a", "rampa_b", "degrau_a", "degrau_b"):
            out["prcc"][nome][k] = an.prcc_com_intervalo(ls, k)
    return out


v = gr.num


def tabela(cab, linhas):
    return "\n".join(["| " + " | ".join(cab) + " |", "|" + "---|" * len(cab)] + ["| " + " | ".join(l) + " |" for l in linhas])


def t_ordem(r):
    ls = []
    for (f, c), x in r.items():
        s = x["rampa"]
        ls.append([NOMES[f], gr.CORPO[c], str(x["n"]), v(s["spearman"], 3), f"{x['invertidos']} de {x['pares_2_graus']}",
                   f"{x['continuam_no_top10']} de 10" if x["n"] >= MIN_PRCC else "—",
                   f"{v(s['ganho_mediano'], 1)}° ({v(s['ganho_min'], 0)} a {v(s['ganho_max'], 0)})",
                   f"{v(x['degrau']['ganho_mediano'], 1)} cm ({v(x['degrau']['ganho_min'], 0)} a {v(x['degrau']['ganho_max'], 0)})"])
    return tabela(["Rodada", "Corpo", "Projetos", "Spearman da rampa", "Pares invertidos (≥ 2°)", "Seguem nos 10 melhores",
                   "Rampa: mediana (extremos)", "Degrau: mediana (extremos)"], ls)


FOLGA = [("abaixo de 0,35", 0, 0.35), ("de 0,35 a 1", 0.35, 1), ("acima de 1", 1, 1e9)]


def t_folga(pares):
    """Ganho de rampa por folga do motor: torque / (peso por roda × raio), sem a massa do motor."""
    ls = []
    for (f, c), ps in pares.items():
        g, cels = rf.ontem.CORPOS[c], []
        for _, a, b in FOLGA:
            d = [p["rampa_b"] - p["rampa_a"] for p in ps if a <= p["torque"] / (p["massa"] * g / 6 * p["raio"]) < b]
            cels.append(f"{v(statistics.median(d), 1)}° ({v(min(d), 0)} a {v(max(d), 0)}), {len(d)} projetos" if d else "—")
        ls.append([NOMES[f], gr.CORPO[c], *cels])
    return tabela(["Rodada", "Corpo", *(n for n, _, _ in FOLGA)], ls)


def t_raio(r):
    ls = []
    for (f, c), x in r.items():
        for grupo, nome in (("todos", "todos"), ("motor_de_sobra", "motor de sobra")):
            q = x["prcc"][grupo]
            if "rampa_a" not in q:
                continue
            for m in ("rampa", "degrau"):
                def cel(k):
                    a, lo, hi = q[k]["raio"]
                    outro = max((p for p in q[k] if p != "raio"), key=lambda p: abs(q[k][p][0]))
                    return f"{v(a)} ({v(lo)} a {v(hi)})", f"{gr.NOME[outro]} {v(q[k][outro][0])}"
                (a, _), (b, ob) = cel(m + "_a"), cel(m + "_b")
                ls.append([NOMES[f], gr.CORPO[c], f"{nome} ({q['n']})", m, a, b, ob])
    return tabela(["Rodada", "Corpo", "Grupo", "Medida", "Raio ontem (95 %)", "Raio hoje (95 %)", "Maior entre os outros, hoje"], ls)


def t_duelo(ontem):
    ls = []
    for c in ("lua", "terra"):
        o = {i: (ontem[i][f"rampa_{c}"], ontem[i][f"degrau_{c}"], ontem[i]["massa"]) for i in ("pragyan", "p044")}
        linhas = [("roda lisa, motor sem peso (ontem)", o)]
        for f in NOMES:
            d = {l["id"]: (l["rampa"], l["degrau"], l["massa_total"]) for l in ler(f"{f}_{c}.csv") if not l["falha"] and not l["invalido"]}
            if {"pragyan", "p044"} <= set(d):
                linhas.append((NOMES[f], d))
        for nome, d in linhas:
            p, q = d["pragyan"], d["p044"]
            ls.append([gr.CORPO[c], nome, *(f"{v(x[0])}° · {v(x[1])} cm · {v(x[2], 1)} kg" for x in (p, q)),
                       f"{v(q[0] - p[0])}° · {v(q[1] - p[1])} cm"])
    return tabela(["Corpo", "Rodada", "Pragyan", "p044", "Vantagem do p044"], ls)


def t_ensaio():
    ls = [[("Ding 2011" if l["fonte"].startswith("ding") else "Wang e Han 2016"), v(100 * l["patinacao"], 0) + " %", v(l["tracao_lisa_ensaio"], 1),
           v(l["tracao_lisa"], 1), v(l["ganho_ensaio"], 1), v(l["ganho_arco"], 1), v(l["ganho_bekker"], 1),
           *("—" if l[k] == "" else f"{v(100 * l[k], 0)} %" for k in ("erro_arco", "erro_bekker"))] for l in ler("roda_ensaio.csv")]
    return tabela(["Ensaio", "Patinação", "Lisa medida (N)", "Lisa no banco (N)", "Ganho medido (N)", "Ganho `arco`", "Ganho `bekker`", "Erro `arco`", "Erro `bekker`"], ls)


def t_alturas():
    a = {(l["id"], l["corpo"], l["modelo"], int(l["altura_mm"])): l.get("rampa", "") for l in ler("alturas.csv") if not l["falha"]}
    ls = [[i, gr.CORPO[c], f"`{m}`", *(f"{v(a[i, c, m, h])}°" if (i, c, m, h) in a else "—" for h in rf.ALTURAS_MM)]
          for i in ("pragyan", "p044") for c in ("lua", "terra") for m in ("arco", "bekker")]
    return tabela(["Projeto", "Corpo", "Fórmula", *(f"{h} mm" for h in rf.ALTURAS_MM)], ls)


def t_projetos(ontem):
    cols = [("garra", "lua"), ("bekker", "lua"), ("garra8", "lua"), ("piso", "lua"), ("garra_piso", "lua"), ("garra_teto", "lua"), ("garra", "terra")]
    d = {k: {l["id"]: l for l in ler(f"{k[0]}_{k[1]}.csv")} for k in cols}
    cols = [k for k in cols if d[k]]

    def cel(l):
        return "—" if l is None else "falhou" if l["falha"] else f"{v(l['rampa'])}°/{v(l['degrau'])}" + ("*" if l["invalido"] else "")
    ls = []
    for p in ler("projetos.csv"):
        o, i = ontem[p["id"]], p["id"]
        ls.append([i, v(100 * p["raio"], 1), v(p["massa"], 1), v(p["torque"]), f"{v(o['rampa_lua'])}°/{v(o['degrau_lua'])}",
                   *(cel(d[k].get(i)) for k in cols)] + ([] if ("garra", "terra") not in cols else [f"{v(o['rampa_terra'])}°/{v(o['degrau_terra'])}"]))
    return tabela(["Projeto", "Raio (cm)", "Massa (kg)", "Torque (N·m)", "Ontem, Lua", *(f"{NOMES[f]}, {gr.CORPO[c]}" for f, c in cols)]
                  + (["Ontem, Terra"] if ("garra", "terra") in cols else []), ls)


# ---- gráficos ---------------------------------------------------------------

def gravar_svg(s, nome):
    corpo = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {s.w} {s.h}" role="img" font-family="\'IBM Plex Sans\', system-ui, sans-serif">'
             f'{s.cab}\n<rect width="{s.w}" height="{s.h}" fill="{gr.FUNDO}"/>\n' + "\n".join(s.p) + "\n</svg>\n")
    with open(os.path.join(SAIDA, nome), "w", encoding="utf-8") as f:
        f.write(corpo)


def g_antes_depois(pares):
    """Cada círculo junta os projetos com os mesmos dois valores."""
    s = gr.Svg(900, 500, "Rampa máxima na Lua, antes e depois", "Horizontal: ontem, com roda lisa e motor sem peso. Vertical: hoje. "
               "Acima da diagonal o projeto melhorou. O tamanho do círculo é o número de projetos.")
    for i, (titulo, ps) in enumerate(pares):
        x0 = 80 + i * 420
        e = gr.Eixos(s, x0, 60, 360, 360, (-3, 36), (-3, 36))
        ticks = (0, 5, 10, 15, 20, 25, 30, 35)
        e.desenhar(ticks, ticks, "ontem (graus)", rotulo_y=True)
        s.linha(e.px(0), e.py(0), e.px(35), e.py(35), gr.FRACA, 1, 'stroke-dasharray="4 4"')
        s.texto(x0, 36, titulo, gr.TINTA, 15, peso=600)
        grupos = {}
        for p in ps:
            grupos.setdefault((p["rampa_a"], p["rampa_b"]), []).append(p["id"])
        px = lambda a: e.px(-2.5 if a == -1 else a)
        for (a, b), ids in sorted(grupos.items(), key=lambda g: -len(g[1])):
            s.ponto(px(a), e.py(b), 4 + 2.2 * len(ids) ** 0.5, gr.COR["lua"], f"{v(a)}° → {v(b)}°: {', '.join(ids)}", 0.85)
        for p in ps:
            if p["id"] in ("pragyan", "p044"):
                x, y = px(p["rampa_a"]), e.py(p["rampa_b"])
                s.losango(x, y, 6, f"{p['id']}: {v(p['rampa_a'])}° → {v(p['rampa_b'])}°")
                dy = 60 if p["id"] == "pragyan" else 40
                s.linha(x, y + 7, x + 14, y + dy - 12, gr.FRACA)
                s.texto(x + 6, y + dy, "Pragyan" if p["id"] == "pragyan" else "p044", gr.TINTA, 13)
    s.texto(22, 36, "hoje", gr.MEIA, 13)
    s.texto(80, 485, "Linha tracejada: nada mudou. Círculo maior: mais projetos no mesmo ponto. Losango: os dois destacados.", gr.FRACA, 13)
    gravar_svg(s, "antes_depois.svg")


def g_alturas():
    s = gr.Svg(900, 440, "Rampa máxima contra a altura da garra", "Pragyan e p044, 12 garras, Lua e Terra, pelas duas fórmulas.")
    d = [l for l in ler("alturas.csv") if not l["falha"]]
    cor = {"p044": gr.COR["lua"], "pragyan": gr.COR["terra"]}
    for i, c in enumerate(("lua", "terra")):
        x0 = 80 + i * 420
        e = gr.Eixos(s, x0, 60, 320, 300, (0, 16), (10, 36))
        e.desenhar(rf.ALTURAS_MM, (10, 15, 20, 25, 30, 35), "altura da garra (mm)")
        s.texto(x0, 36, f"{gr.CORPO[c]}: rampa máxima (graus)", gr.TINTA, 15, peso=600)
        for q in ("p044", "pragyan"):
            for m in ("bekker", "arco"):
                ls = sorted((l["altura_mm"], l["rampa"]) for l in d if (l["id"], l["corpo"], l["modelo"]) == (q, c, m))
                for (a, b), (a2, b2) in zip(ls, ls[1:]):
                    s.linha(e.px(a), e.py(b), e.px(a2), e.py(b2), cor[q], 2, 'stroke-linecap="round"' + (' stroke-dasharray="2 5"' if m == "bekker" else ""))
                for a, b in ls:
                    s.ponto(e.px(a), e.py(b), 4.5, cor[q], f"{q}, {m}, {v(a)} mm: {v(b)}°")
    gr.legenda(s, 80, 424, [(cor["p044"], "ponto", "p044"), (cor["pragyan"], "ponto", "Pragyan")])
    s.texto(300, 424, "linha cheia: fórmula arco · pontilhada: fórmula bekker", gr.MEIA, 13)
    gravar_svg(s, "alturas.svg")


def main():
    os.makedirs(SAIDA, exist_ok=True)
    ontem = {l["id"]: l for l in rf.carregar_ontem()}
    r, fora, pares = {}, {}, {}
    for c in ("lua", "terra"):
        for f in NOMES:
            p, x = parear(f, c, ontem)
            if len(p) >= 3:
                r[f, c], pares[f, c] = comparar(p, c), p
            if x:
                fora[f"{f}_{c}"] = x
    with open(os.path.join(SAIDA, "resumo.json"), "w", encoding="utf-8") as f:
        json.dump({"rodadas": {"_".join(k): x for k, x in r.items()}, "fora": fora}, f, ensure_ascii=False, indent=1)
        f.write("\n")
    if ("garra", "lua") in pares:
        g_antes_depois([(t, pares[k, "lua"]) for t, k in (("Com garra", "garra"), ("Com garra e motor que pesa (piso)", "garra_piso")) if (k, "lua") in pares])
    if ler("alturas.csv"):
        g_alturas()
    blocos = {"ordem": t_ordem(r), "folga": t_folga(pares), "raio": t_raio(r), "duelo": t_duelo(ontem), "ensaio": t_ensaio(), "alturas": t_alturas(), "projetos": t_projetos(ontem)}
    readme = os.path.join(SAIDA, "README.md")
    if os.path.exists(readme) and "--mostrar" not in sys.argv:
        with open(readme, encoding="utf-8") as f:
            t = f.read()
        for k, b in blocos.items():
            t, n = re.subn(rf"(<!-- auto:{k} -->\n).*?(\n?<!-- /auto -->)", lambda m: m[1] + "\n" + b + "\n\n<!-- /auto -->", t, flags=re.S)
            if n != 1:
                sys.exit(f"README sem o bloco auto:{k}")
        with open(readme, "w", encoding="utf-8") as f:
            f.write(t)
    else:
        for k, b in blocos.items():
            print(f"\n## {k}\n{b}")
    print("fora da conta:", fora or "nenhum")


if __name__ == "__main__":
    main()
